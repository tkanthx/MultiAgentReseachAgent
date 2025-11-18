import os
import boto3
import json, logging
from openai import OpenAI
from pinecone import Pinecone

ssm_client = boto3.client('ssm',region_name='us-east-1')

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

try:
    openai_key = ssm_client.get_parameter(Name='/mcp/openai_api_key', WithDecryption=True)['Parameter']['Value']
    os.environ['OPENAI_API_KEY'] = openai_key
    logger.debug("OPENAI_API_KEY set")
except Exception as e:
    logger.error("Failed to fetch OPENAI_API_KEY: %s", e)
    raise ValueError(f"Failed to fetch OPENAI_API_KEY from SSM: {e}")

try:
    pinecone_key = ssm_client.get_parameter(Name='/mcp/pinecone_api_key', WithDecryption=True)['Parameter']['Value']
    os.environ['PINECONE_API_KEY'] = pinecone_key
    logger.debug("PINECONE_API_KEY set")
except Exception as e:
    logger.error("Failed to fetch PINECONE_API_KEY: %s", e)
    raise ValueError(f"Failed to fetch PINECONE_API_KEY from SSM: {e}")

try:
    pinecone_index_name = ssm_client.get_parameter(Name='/mcp/pinecone_meeting_notes_index_name', WithDecryption=True)['Parameter']['Value']
    logger.debug("pinecone_index_name set")
except Exception as e:
    logger.error("Failed to fetch pinecone_index_name: %s", e)
    raise ValueError(f"Failed to fetch pinecone_index_name from SSM: {e}")

try:
    open_ai_embedding_model_name = ssm_client.get_parameter(Name='/mcp/open_ai_embedding_model_name', WithDecryption=True)['Parameter']['Value']
    os.environ['PINECONE_API_KEY'] = pinecone_key
    logger.debug("PINECONE_API_KEY set")
except Exception as e:
    logger.error("Failed to fetch PINECONE_API_KEY: %s", e)
    raise ValueError(f"Failed to fetch PINECONE_API_KEY from SSM: {e}")

# Initialize shared clients and tools at module level for efficiency
logger.debug("Initializing OpenAI client")
openai_client = OpenAI()
logger.debug("OpenAI client initialized")

logger.debug("Initializing Pinecone client")
pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
logger.debug("Pinecone client initialized")



def vector_tool(query: str) -> str:
    """Semantic search in meeting notes vector DB for customer insights."""
    logger.debug("Performing vector search with query: %s", query)
    try:
        index = pc.Index(pinecone_index_name)
        logger.debug("Pinecone index loaded")
        emb = openai_client.embeddings.create(model=open_ai_embedding_model_name, input=query)
        logger.debug("Embedding created: %s", emb)
        vector = emb.data[0].embedding

        results = index.query(
            vector=vector,
            top_k=5,
            include_metadata=True,
            namespace="demo-notes"
        )
        logger.debug("Query results: %s", results)
        # Normalize result into a list of dicts
        cleaned = []
        for match in results.get("matches", []):  # v3 client returns dict
            cleaned.append({
                "id": match.get("id"),
                "score": match.get("score"),
                "metadata": match.get("metadata", {}),
            })
        logger.debug("Cleaned results: %s", cleaned)
        return json.dumps(cleaned, indent=2, default=str)
    except Exception as e:
        logger.error("Vector tool failed: %s", e)
        return json.dumps({"error": str(e)})


def handler(event, context):
    try:
       input_query = event['query']
       result = vector_tool(input_query)
       return result
    except Exception as e:
        logger.exception("python-repl-tool failed")
        return {"error": str(e)}