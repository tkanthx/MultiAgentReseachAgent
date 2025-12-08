# tools.py
import json
import os
from typing import Annotated

import psycopg2
from openai import OpenAI

from langchain_core.tools import tool
from langchain_tavily import TavilySearch
from langchain_experimental.utilities import PythonREPL
from pinecone.grpc import PineconeGRPC as Pinecone

from project2_multiagent.utils.logger import logger

openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))

# Initializes the Tavily search tool for web research, limited to 5 results per query
logger.debug("Initializing TavilySearch tool with max_results=5")
tavily_tool = TavilySearch(max_results=5)
logger.info("Tavily search tool initialized successfully")

# Initializes a stateful Python REPL tool for code execution, used primarily for chart generation
logger.debug("Initializing PythonREPL tool")
repl = PythonREPL()
logger.info("Python REPL tool initialized successfully")

@tool
def python_repl_tool(
    code: Annotated[str, "The python code to execute to generate your chart."],
):
    """Use this to execute python code. You will be used to execute python code
    that generates charts. Only print the chart once.
    This is visible to the user."""
    logger.debug(f"Executing Python code: {code[:100]}...")
    try:
        result = repl.run(code)
        logger.debug("Python code executed successfully")
    except BaseException as e:
        logger.error(f"Failed to execute Python code: {repr(e)}")
        return f"Failed to execute. Error: {repr(e)}"
    result_str = (
        f"Successfully executed:\n```python\n{code}\n```\nStdout: {result}"
    )
    final_response = (
        result_str
        + "\n\nIf you have completed all tasks, respond with FINAL ANSWER."
    )
    logger.debug("Python REPL tool execution completed")
    return final_response

@tool
def postgres_tool(query: str) -> str:
    """Run a SQL query against the sales_deals Postgres database."""
    try:
        conn = psycopg2.connect(
            host=os.getenv("PGHOST", "database-1.c8fwu0uo82lj.us-east-1.rds.amazonaws.com"),
            port=os.getenv("PGPORT", 5432),
            dbname=os.getenv("PGDATABASE", "postgres"),
            user=os.getenv("PGUSER", "postgres"),
            password=os.getenv("PGPASSWORD", "postgres")
        )
        with conn.cursor() as cur:
            cur.execute(query)
            rows = cur.fetchall()
        conn.close()
        return str(rows)
    except Exception as e:
        return f"Postgres query failed: {e}"

@tool
def vector_tool(query: str) -> str:
    """Semantic search in meeting notes vector DB for customer insights."""
    try:
        index = pc.Index("meeting-notes-embeddings")
        emb = openai_client.embeddings.create(model="text-embedding-3-small", input=query)
        vector = emb.data[0].embedding

        results = index.query(
            vector=vector,
            top_k=5,
            include_metadata=True,
            namespace="demo-notes"
        )
        # Normalize result into a list of dicts
        cleaned = []
        for match in results.get("matches", []):  # v3 client returns dict
            cleaned.append({
                "id": match.get("id"),
                "score": match.get("score"),
                "metadata": match.get("metadata", {}),
            })
        return json.dumps(cleaned, indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})