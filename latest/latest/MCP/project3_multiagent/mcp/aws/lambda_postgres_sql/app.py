import json, logging
import boto3
import psycopg2

secrets_client = boto3.client('secretsmanager',region_name='us-east-1')

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def fetch_db_credentials():
    logger.debug("Fetching DB credentials from Secrets Manager")
    try:
        secret_value = secrets_client.get_secret_value(SecretId='/mcp/postgres')
        logger.debug("Secret value retrieved: %s", secret_value)
        if 'SecretString' in secret_value:
            creds = json.loads(secret_value['SecretString'])
            logger.debug("Parsed credentials: %s", creds)
            return creds
        else:
            logger.error("Secret not found or invalid format")
            raise ValueError("Secret not found or invalid format")
    except Exception as e:
        logger.error("Failed to fetch DB credentials: %s", e)
        raise ValueError(f"Failed to fetch DB credentials from Secrets Manager: {e}")

def postgres_tool(query: str) -> str:
    """Run a SQL query against the sales_deals Postgres database."""
    logger.debug("Executing Postgres query: %s", query)
    try:
        db_creds = fetch_db_credentials()
        logger.debug("DB creds fetched: %s", db_creds)
        print("db_creds",db_creds)
        conn = psycopg2.connect(
            host=db_creds.get('host', 'database-1.c8fwu0uo82lj.us-east-1.rds.amazonaws.com'),
            port=db_creds.get('port', 5432),
            dbname=db_creds.get('dbname', 'postgres'),
            user=db_creds.get('username', 'postgres'),
            password=db_creds.get('password', 'postgres'),
        )
        logger.debug("Postgres connection established")
        with conn.cursor() as cur:
            cur.execute(query)
            rows = cur.fetchall()
            logger.debug("Query results: %s", rows)
        conn.close()
        logger.debug("Postgres connection closed")
        return str(rows)
    except Exception as e:
        logger.error("Postgres query failed: %s", e)
        return f"Postgres query failed: {e}"


def handler(event, context):
    try:
       input_query = event['query']
       result = postgres_tool(input_query)
       return result
    except Exception as e:
        logger.exception("python-repl-tool failed")
        return {"error": str(e)}