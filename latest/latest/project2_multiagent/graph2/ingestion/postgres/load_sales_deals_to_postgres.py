#!/usr/bin/env python3
"""
Load sales deals CSV into Postgres with logging.

Usage:
  export PGHOST=localhost PGPORT=5432 PGDATABASE=postgres PGUSER=postgres PGPASSWORD=***
  python load_sales_deals_to_postgres.py /path/to/sales_deals_1000.csv

Requires: pip install psycopg2-binary pandas tqdm
"""

import os
import io
import logging
import pandas as pd
import psycopg2
from psycopg2.extras import execute_batch
from tqdm import tqdm

# --- Logging setup ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("sales-deals-loader")

DDL = """
CREATE TABLE IF NOT EXISTS sales.sales_deals (
    deal_id        VARCHAR(32) PRIMARY KEY,
    customer_name  VARCHAR(255) NOT NULL,
    deal_value     NUMERIC(12,2) NOT NULL,
    close_date     DATE NOT NULL,
    sales_stage    VARCHAR(64) NOT NULL,
    win_status     BOOLEAN NOT NULL,
    sales_rep      VARCHAR(128) NOT NULL,
    product_line   VARCHAR(128) NOT NULL
);
"""

# def connect():
#     log.debug("Connecting to Postgres...")
#     return psycopg2.connect(
#         host=os.getenv("PGHOST", "database-1.cwxiaga6esxp.us-east-1.rds.amazonaws.com"),
#         port=int(os.getenv("PGPORT", "5432")),
#         dbname=os.getenv("PGDATABASE", "postgres"),
#         user=os.getenv("PGUSER", "postgres"),
#         password=os.getenv("PGPASSWORD", "Root#1234")
#     )

def connect():
    log.debug("Connecting to Postgres...")
    return psycopg2.connect(
        host=os.getenv("PGHOST", "database-1.c8fwu0uo82lj.us-east-1.rds.amazonaws.com"),
        port=int(os.getenv("PGPORT", "5432")),
        dbname=os.getenv("PGDATABASE", "postgres"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD", "postgres")
    )


def copy_via_stream(conn, df: pd.DataFrame):
    log.info("Attempting fast COPY load...")
    buf = io.StringIO()
    df.to_csv(buf, index=False, header=False)
    buf.seek(0)
    with conn.cursor() as cur:
        cur.copy_expert(
            sql="""COPY sales.sales_deals (deal_id, customer_name, deal_value, close_date, sales_stage, win_status, sales_rep, product_line)
                   FROM STDIN WITH (FORMAT CSV)""",
            file=buf
        )
    conn.commit()
    log.info(f"COPY loaded {len(df)} rows into sales.sales_deals")

def upsert_executemany(conn, df: pd.DataFrame):
    log.info("Using fallback upsert method...")
    rows = list(df.itertuples(index=False, name=None))
    sql = """
    INSERT INTO sales.sales_deals (deal_id, customer_name, deal_value, close_date, sales_stage, win_status, sales_rep, product_line)
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    ON CONFLICT (deal_id) DO UPDATE SET
        customer_name = EXCLUDED.customer_name,
        deal_value = EXCLUDED.deal_value,
        close_date = EXCLUDED.close_date,
        sales_stage = EXCLUDED.sales_stage,
        win_status = EXCLUDED.win_status,
        sales_rep = EXCLUDED.sales_rep,
        product_line = EXCLUDED.product_line;
    """
    with conn.cursor() as cur:
        for chunk_start in tqdm(range(0, len(rows), 500), desc="Upserting batches"):
            batch = rows[chunk_start: chunk_start + 500]
            execute_batch(cur, sql, batch, page_size=500)
    conn.commit()
    log.info(f"✅ Upserted {len(df)} rows into sales.sales_deals")

def main(csv_path: str):
    log.info(f"Loading CSV: {csv_path}")
    df = pd.read_csv(csv_path, dtype={
        "DEAL_ID": str,
        "CUSTOMER_NAME": str,
        "DEAL_VALUE": float,
        "CLOSE_DATE": str,
        "SALES_STAGE": str,
        "WIN_STATUS": bool,
        "SALES_REP": str,
        "PRODUCT_LINE": str,
    })
    df.columns = [c.lower() for c in df.columns]
    log.info(f"Read {len(df)} rows from {csv_path}")

    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute(DDL)
        conn.commit()
        log.info("Ensured table sales.sales_deals exists")

        try:
            copy_via_stream(conn, df)
        except Exception as e:
            log.warning(f"COPY failed ({e}); falling back to batched upsert...")
            upsert_executemany(conn, df)
    finally:
        conn.close()
        log.info("Closed database connection")

if __name__ == "__main__":
    main("/mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/project2_multiagent/graph2/ingestion/postgres/data/sales_deals_1000.csv")