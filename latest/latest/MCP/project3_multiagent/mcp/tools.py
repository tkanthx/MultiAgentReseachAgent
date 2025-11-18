import json
import os

import psycopg2
from openai import OpenAI

from pinecone import Pinecone
from langchain_tavily import TavilySearch
from langchain_experimental.utilities import PythonREPL

# Initialize shared clients and tools at module level for efficiency
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
tavily_tool = TavilySearch(max_results=5)
repl = PythonREPL()  # Stateful REPL for code execution

def register(mcp):
    @mcp.tool()
    def python_repl_tool(code: str):
        """Use this to execute python code. You will be used to execute python code
        that generates charts. Only print the chart once.
        This is visible to the user."""
        try:
            result = repl.run(code)
        except BaseException as e:
            return f"Failed to execute. Error: {repr(e)}"
        result_str = (
            f"Successfully executed:\n```python\n{code}\n```\nStdout: {result}"
        )
        final_response = (
            result_str
            + "\n\nIf you have completed all tasks, respond with FINAL ANSWER."
        )
        return final_response

    @mcp.tool()
    def postgres_tool(query: str) -> str:
        """Run a SQL query against the sales_deals Postgres database."""
        try:
            conn = psycopg2.connect(
                host=os.getenv("PGHOST", "localhost"),
                port=os.getenv("PGPORT", 5432),
                dbname=os.getenv("PGDATABASE", "postgres"),
                user=os.getenv("PGUSER", "root"),
                password=os.getenv("PGPASSWORD", "root@123"),
            )
            with conn.cursor() as cur:
                cur.execute(query)
                rows = cur.fetchall()
            conn.close()
            return str(rows)
        except Exception as e:
            return f"Postgres query failed: {e}"

    @mcp.tool()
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

    @mcp.tool()
    def tavily_search(query: str) -> str:
        """Perform a web search using TavilySearch and return the results."""
        return tavily_tool.invoke(query)