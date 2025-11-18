#!/usr/bin/env python3
"""
Upsert meeting notes into Pinecone with embeddings + metadata (with logging + diagnostics).

Usage:
  export OPENAI_API_KEY=... PINECONE_API_KEY=...
  # optional:
  # export PINECONE_INDEX=meeting-notes-embeddings
  # export PINECONE_ENVIRONMENT=us-east-1
  # export NAMESPACE=demo-notes
  # export LOG_LEVEL=DEBUG
  python upsert_meeting_notes_to_pinecone.py /path/to/sales_meeting_notes_extra_500.csv
"""

import os
import sys
import time
import uuid
import math
import logging
from typing import Iterable, List, Dict, Any, Tuple

import pandas as pd
from tqdm import tqdm

# --- .env (optional but recommended) ---
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

# --- Logging ---
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("pinecone-upsert")

# --- Embeddings (OpenAI) ---
from openai import OpenAI
EMBED_MODEL = "text-embedding-3-small"  # 1536-dim
EMBED_DIM = 1536

# --- Pinecone: support both v3 class API and legacy module API ---
PC_MODE = None  # "class" or "legacy"
pc = None
ServerlessSpec = None  # type: ignore

INDEX_NAME = os.getenv("PINECONE_INDEX", "meeting-notes-embeddings")
NAMESPACE = os.getenv("NAMESPACE", "demo-notes")
PC_ENV = os.getenv("PINECONE_ENVIRONMENT", "us-east-1")  # used in legacy init

# ---------------------- Helpers ---------------------- #
def require_env(var: str):
    val = os.getenv(var)
    if not val:
        log.error(f"Missing required environment variable: {var}")
        sys.exit(1)
    return val

def chunker(seq: List[Dict[str, Any]], size: int) -> Iterable[List[Dict[str, Any]]]:
    for pos in range(0, len(seq), size):
        yield seq[pos:pos + size]

def with_retries(fn, *, attempts=5, backoff=0.8, exc_types=(Exception,), label="operation"):
    last = None
    for i in range(1, attempts + 1):
        try:
            return fn()
        except exc_types as e:
            last = e
            sleep = backoff * (2 ** (i - 1))
            log.warning(f"{label} failed (attempt {i}/{attempts}): {e}. Retrying in {sleep:.1f}s...")
            time.sleep(sleep)
    log.error(f"{label} failed after {attempts} attempts: {last}")
    raise last

def get_embedding(client: OpenAI, text: str) -> List[float]:
    clean = " ".join(str(text).split())
    def _call():
        resp = client.embeddings.create(model=EMBED_MODEL, input=clean)
        return resp.data[0].embedding
    emb = with_retries(_call, label="openai.embeddings.create")
    if len(emb) != EMBED_DIM:
        raise ValueError(f"Embedding dim mismatch: expected {EMBED_DIM}, got {len(emb)}")
    return emb

# ---------------------- Pinecone setup ---------------------- #
def init_pinecone():
    """
    Try modern class API first: from pinecone import Pinecone, ServerlessSpec
    Fallback to legacy module API: import pinecone; pinecone.init(...)
    """
    global PC_MODE, pc, ServerlessSpec
    try:
        from pinecone import Pinecone as PineconeClass, ServerlessSpec as _ServerlessSpec  # type: ignore
        api_key = require_env("PINECONE_API_KEY")
        pc = PineconeClass(api_key=api_key)
        ServerlessSpec = _ServerlessSpec
        PC_MODE = "class"
        log.info("Using Pinecone class API (v3+ style).")
    except Exception as e:
        log.info(f"Class API import failed ({e}); trying legacy module API.")
        import pinecone as pinecone_legacy  # type: ignore
        pinecone_legacy.init(api_key=require_env("PINECONE_API_KEY"), environment=PC_ENV)
        pc = pinecone_legacy
        PC_MODE = "legacy"
        log.info("Using Pinecone legacy module API.")

def list_indexes() -> List[str]:
    if PC_MODE == "class":
        # pc.list_indexes() -> list of dicts [{'name': '...'}, ...]
        try:
            return [i["name"] for i in pc.list_indexes()]  # type: ignore[attr-defined]
        except TypeError:
            # Some builds return objects with .name
            return [getattr(i, "name", i["name"]) for i in pc.list_indexes()]  # type: ignore
    else:
        return pc.list_indexes()

def create_index_if_needed(name: str, dimension: int = EMBED_DIM, metric: str = "cosine"):
    existing = list_indexes()
    if name in existing:
        log.info(f"Index '{name}' already exists.")
        return
    log.info(f"Creating index '{name}' (dim={dimension}, metric={metric})...")
    if PC_MODE == "class":
        pc.create_index(  # type: ignore[attr-defined]
            name=name,
            dimension=dimension,
            metric=metric,
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )
    else:
        pc.create_index(name, dimension=dimension, metric=metric)
    # Wait a bit for readiness (lightweight)
    time.sleep(5)
    log.info("Index creation requested. Proceeding...")

def get_index(name: str):
    if PC_MODE == "class":
        return pc.Index(name)  # type: ignore[attr-defined]
    return pc.Index(name)

def describe_stats(index, namespace: str) -> Dict[str, Any]:
    try:
        stats = index.describe_index_stats(filter=None, namespace=namespace)
        return stats
    except TypeError:
        # Some versions: describe_index_stats() no namespace arg; returns all
        return index.describe_index_stats()

def upsert_batch(index, vectors: List[Dict[str, Any]], namespace: str) -> int:
    """
    Returns number of upserted vectors (best effort; depends on client response shape).
    """
    def _call():
        return index.upsert(vectors=vectors, namespace=namespace)
    resp = with_retries(_call, label="pinecone.upsert")
    # Normalize count across client versions
    if isinstance(resp, dict) and "upserted_count" in resp:
        return int(resp["upserted_count"])
    if hasattr(resp, "upserted_count"):
        return int(getattr(resp, "upserted_count"))
    # Fallback: assume success for all in batch
    return len(vectors)

# ---------------------- Main ---------------------- #
def main(csv_path: str):
    # Check keys early
    require_env("OPENAI_API_KEY")
    require_env("PINECONE_API_KEY")

    # Init clients
    openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    init_pinecone()
    create_index_if_needed(INDEX_NAME, EMBED_DIM, "cosine")
    index = get_index(INDEX_NAME)

    # Read CSV
    log.info(f"Loading CSV: {csv_path}")
    df = pd.read_csv(csv_path)
    if "text" not in df.columns or "id" not in df.columns:
        raise ValueError("CSV must contain at least 'id' and 'text' columns.")

    # Prepare records
    log.info("Generating embeddings and preparing vectors...")
    records: List[Dict[str, Any]] = []
    for _, r in tqdm(df.iterrows(), total=len(df), desc="Embedding"):
        metadata = {
            "company": r.get("company"),
            "feature": r.get("feature"),
            "discussion_topic": r.get("discussion_topic"),
            "legacy_system": r.get("legacy_system"),
            "concern": r.get("concern"),
            "questions": r.get("questions"),
            "budget_timeline": r.get("budget_timeline"),
            "initiative": r.get("initiative"),
            "char_len": int(r.get("char_len", 0)) if pd.notna(r.get("char_len", 0)) else 0,
            "word_count": int(r.get("word_count", 0)) if pd.notna(r.get("word_count", 0)) else 0,
            "text": r["text"]
        }
        emb = get_embedding(openai_client, r["text"])
        rec_id = str(r["id"]) if pd.notna(r["id"]) else str(uuid.uuid4())
        records.append({"id": rec_id, "values": emb, "metadata": metadata})

    # Upsert
    BATCH_SIZE = int(os.getenv("BATCH_SIZE", "100"))
    total = len(records)
    upserted = 0
    log.info(f"Upserting {total} vectors to Pinecone index='{INDEX_NAME}' namespace='{NAMESPACE}' (batch={BATCH_SIZE})...")
    for batch in tqdm(list(chunker(records, BATCH_SIZE)), desc="Upserting"):
        count = upsert_batch(index, batch, NAMESPACE)
        upserted += count
        log.debug(f"Batch upserted_count={count}")

    log.info(f"Upsert complete. Requested={total} Reported upserted={upserted}")

    # Post-run stats
    stats = describe_stats(index, NAMESPACE)
    log.info(f"Index stats (raw): {stats}")

    # Try to surface a sensible count for this namespace
    ns_total = None
    try:
        ns_total = stats.get("namespaces", {}).get(NAMESPACE, {}).get("vector_count")
    except Exception:
        pass
    if ns_total is not None:
        log.info(f"Namespace '{NAMESPACE}' vector_count: {ns_total}")
    else:
        log.info("Could not parse namespace vector_count from stats (client/version dependent).")

if __name__ == "__main__":
    main("./data/sales_meeting_notes_extra_500.csv")