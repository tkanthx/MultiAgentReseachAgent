# Multi-Agent Research Assistant with AWS Bedrock Integration

A sophisticated multi-agent AI system that orchestrates specialized agents locally while leveraging AWS Bedrock Agent Gateway for tools and prompt management. Built with LangGraph, LangChain, and Model Context Protocol (MCP).

## Architecture Overview

This system uses a **hybrid architecture**:

```
┌─────────────────────────────────────────────────────────┐
│  LOCAL EXECUTION                                        │
│  ┌────────────────────────────────────────────────┐    │
│  │  LangGraph Multi-Agent Orchestrator             │    │
│  │  (graph4_main.py)                               │    │
│  │  ├─ Planner Node                                │    │
│  │  ├─ Executor Node                               │    │
│  │  ├─ Web Researcher Agent                        │◄───┼───┐
│  │  ├─ Data Researcher Agent                       │◄───┼───┤
│  │  ├─ Chart Generator Agent                       │◄───┼───┤ AWS SigV4
│  │  ├─ Chart Summarizer Agent                      │◄───┼───┤ Signed Requests
│  │  └─ Synthesizer Agent                           │◄───┼───┤
│  └────────────────────────────────────────────────┘    │   │
│                                                          │   │
│  LOCAL DATA SOURCES                                     │   │
│  ├─ PostgreSQL (sales_deals)                            │   │
│  └─ Pinecone Vector DB (meeting_notes)                  │   │
└──────────────────────────────────────────────────────────┘   │
                                                               │
┌──────────────────────────────────────────────────────────────┘
│  AWS BEDROCK SERVICES
│  ┌───────────────────────────────────────────────────┐
│  │  Bedrock Agent Gateway (MCP Protocol)             │
│  │  ├─ postgres_tool                                 │
│  │  ├─ vector_tool                                   │
│  │  ├─ python_repl_tool                              │
│  │  └─ tavily_search                                 │
│  └───────────────────────────────────────────────────┘
│
│  ┌───────────────────────────────────────────────────┐
│  │  Bedrock Prompt Management                        │
│  │  ├─ web_researcher prompt                         │
│  │  ├─ data_researcher_prompt                        │
│  │  ├─ chart_prompt                                  │
│  │  └─ chart_summary_prompt                          │
│  └───────────────────────────────────────────────────┘
│
│  ┌───────────────────────────────────────────────────┐
│  │  DynamoDB (Optional)                              │
│  │  └─ prompt_management table (ARN mappings)        │
│  └───────────────────────────────────────────────────┘
└─────────────────────────────────────────────────────────
```

### Key Components

1. **Local Multi-Agent System** (`graph4/graph4_main.py`)
   - Orchestrates agent workflow using LangGraph
   - Runs entirely on local machine
   - Manages state and decision-making

2. **AWS Bedrock Agent Gateway**
   - Exposes MCP tools via JSON-RPC protocol
   - Requires AWS SigV4 authentication
   - Provides: `postgres_tool`, `vector_tool`, `python_repl_tool`, `tavily_search`

3. **AWS Bedrock Prompt Management**
   - Centralized prompt storage
   - Version-controlled prompts
   - Optional DynamoDB index for ARN management

4. **Local Data Sources**
   - PostgreSQL: Structured sales deals data
   - Pinecone: Vector embeddings of meeting notes

---

## Prerequisites

### Required Software
- **Python 3.10+**
- **PostgreSQL 12+** (for sales data)
- **AWS CLI configured** with credentials
- **pip** or **conda** for package management

### Required API Keys & Credentials

1. **AWS Credentials** (for Bedrock Agent Gateway)
   - IAM user/role with `bedrock-agent:*` permissions
   - Configured via `aws configure` or environment variables

2. **OpenAI API Key**
   - For LLM models (GPT-4o, o3)
   - For text embeddings (text-embedding-3-small)

3. **Pinecone API Key**
   - For vector database operations

4. **Tavily API Key**
   - For web search functionality

### AWS IAM Permissions Required

Your AWS credentials need the following permissions:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock-agent:CreatePrompt",
        "bedrock-agent:GetPrompt",
        "bedrock-agent:ListPrompts",
        "bedrock-agent:InvokeAgent",
        "bedrock:InvokeModel"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:PutItem",
        "dynamodb:GetItem"
      ],
      "Resource": "arn:aws:dynamodb:*:*:table/prompt_management"
    }
  ]
}
```

---

## Installation

### Step 1: Navigate to Project Directory

```bash
cd /home/tarun/Documents/latest/latest/MCP/project3_multiagent
```

### Step 2: Create and Activate Virtual Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # On Linux/Mac
# OR
venv\Scripts\activate  # On Windows
```

### Step 3: Install Python Dependencies

```bash
pip install -r requirements_latest.txt
```

### Step 4: Configure AWS CLI

```bash
# Configure AWS credentials (if not already done)
aws configure

# Verify AWS access
aws sts get-caller-identity
```

Expected output:
```json
{
    "UserId": "AIDAI...",
    "Account": "123456789012",
    "Arn": "arn:aws:iam::123456789012:user/your-user"
}
```

---

## Configuration

### Step 1: Create Environment Variables File

Create a `.env` file in the project root:

```bash
# OpenAI Configuration
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxx

# Tavily Search API Key
TAVILY_API_KEY=tvly-xxxxxxxxxxxxx

# PostgreSQL Configuration (Local)
PGHOST=localhost
PGPORT=5432
PGDATABASE=postgres
PGUSER=postgres
PGPASSWORD=your_postgres_password

# Pinecone Configuration
PINECONE_API_KEY=xxxxx-xxxx-xxxx-xxxx-xxxxxxxxxx
PINECONE_INDEX=meeting-notes-embeddings
PINECONE_ENVIRONMENT=us-east-1

# AWS Bedrock Configuration
AWS_REGION=us-east-1
MCP_GATEWAY_URL=https://research-assistant-mcp-noeiqjupep.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp

# Optional: DynamoDB table for prompt ARN management
DYNAMODB_TABLE_NAME=prompt_management

# Optional: Logging
LOG_LEVEL=INFO
```

### Step 2: Verify Configuration Files

Check that the gateway URL in `configs/agent.py` matches your AWS Bedrock Agent Gateway:

```bash
cat configs/agent.py | grep GATEWAY_URL
```

Expected output:
```python
GATEWAY_URL = os.getenv(
    "MCP_GATEWAY_URL",
    "https://research-assistant-mcp-noeiqjupep.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp",
)
```

### Step 3: Update PYTHONPATH (Important!)

Add the project parent directory to PYTHONPATH:

```bash
# Add to ~/.bashrc or ~/.zshrc for persistence
export PYTHONPATH="/home/tarun/Documents/latest/latest/MCP:$PYTHONPATH"

# Or add to current session only
export PYTHONPATH="$(pwd)/..:$PYTHONPATH"
```

---

## Database Setup

### Step 1: Setup PostgreSQL

Ensure PostgreSQL is installed and running:

```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Start PostgreSQL if not running
sudo systemctl start postgresql

# Create database and user if needed
sudo -u postgres psql << EOF
CREATE DATABASE postgres;
CREATE USER postgres WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE postgres TO postgres;
EOF
```

### Step 2: Load Sales Deals Data

Navigate to the postgres ingestion directory and load sample data:

```bash
cd graph4/ingestion/postgres

# Run the loader script
python load_sales_deals_to_postgres.py
```

Expected output:
```
2025-11-08 10:30:15 | INFO | Loading CSV: ./data/sales_deals_1000.csv
2025-11-08 10:30:15 | INFO | Read 1000 rows from ./data/sales_deals_1000.csv
2025-11-08 10:30:15 | INFO | Ensured table sales.sales_deals exists
2025-11-08 10:30:16 | INFO | ✅ Upserted 1000 rows into sales.sales_deals
```

### Step 3: Setup Pinecone Vector Database

Load meeting notes with embeddings into Pinecone:

```bash
# Navigate to vector db ingestion directory
cd ../vector_db

# Run the upsert script
python upsert_meeting_notes_to_pinecone.py
```

This will:
1. Create Pinecone index `meeting-notes-embeddings` (if not exists)
2. Generate embeddings using OpenAI text-embedding-3-small
3. Upsert 500 meeting notes with metadata to namespace `demo-notes`

Expected output:
```
2025-11-08 10:35:00 | INFO | Upserting 500 vectors to Pinecone index='meeting-notes-embeddings'...
Embedding: 100%|████████████| 500/500 [00:45<00:00, 11.2it/s]
Upserting: 100%|█████████████| 5/5 [00:02<00:00, 2.1it/s]
2025-11-08 10:35:50 | INFO | Upsert complete. Requested=500 Reported upserted=500
2025-11-08 10:35:51 | INFO | Namespace 'demo-notes' vector_count: 500
```

### Step 4: Verify Database Connections

```bash
# Return to project root
cd /home/tarun/Documents/latest/latest/MCP/project3_multiagent

# Test PostgreSQL connection
python -c "import psycopg2; conn = psycopg2.connect(host='localhost', dbname='postgres', user='postgres', password='your_password'); print('✅ PostgreSQL Connected'); conn.close()"

# Test Pinecone connection
python -c "from pinecone import Pinecone; pc = Pinecone(api_key='your_api_key'); print('✅ Pinecone Connected'); print(f'Indexes: {[idx[\"name\"] for idx in pc.list_indexes()]}')"
```

---

## AWS Bedrock Setup

### Step 1: Create DynamoDB Table (Optional but Recommended)

Create a DynamoDB table to store prompt ARN mappings:

```bash
aws dynamodb create-table \
    --table-name prompt_management \
    --attribute-definitions \
        AttributeName=prompt_name,AttributeType=S \
    --key-schema \
        AttributeName=prompt_name,KeyType=HASH \
    --billing-mode PAY_PER_REQUEST \
    --region us-east-1
```

### Step 2: Store Prompts in Bedrock Prompt Management

Navigate to the MCP AWS directory and run the prompt loader:

```bash
cd /home/tarun/Documents/latest/latest/MCP/project3_multiagent/mcp/aws

# Store all prompts to Bedrock
python load_prompts.py
```

This will upload all prompts to AWS Bedrock Prompt Management:
- `web_researcher`
- `data_researcher_prompt`
- `chart_prompt`
- `chart_summary_prompt`

Expected output:
```
Prompt 'web_researcher' stored successfully with ARN: arn:aws:bedrock:us-east-1:123456789012:prompt/web_researcher
Stored prompt 'web_researcher' and ARN in DynamoDB table 'prompt_management'.
Prompt 'data_researcher_prompt' stored successfully with ARN: arn:aws:bedrock:us-east-1:123456789012:prompt/data_researcher_prompt
...
```

### Step 3: Verify Prompt Retrieval

Test retrieving a prompt from Bedrock:

```bash
cd /home/tarun/Documents/latest/latest/MCP/project3_multiagent/mcp/aws

# Test prompt retrieval
python get_prompt_by_key.py
```

Expected output should show the data_researcher_prompt content.

### Step 4: Verify AWS Bedrock Agent Gateway Connection

Test the MCP Gateway connection:

```bash
cd /home/tarun/Documents/latest/latest/MCP/project3_multiagent

# Test gateway connectivity
python -c "
import asyncio
from components.mcp_client import GatewayMCPClient
from configs.agent import GATEWAY_URL

async def test():
    client = GatewayMCPClient(GATEWAY_URL)
    tools = await client.list_tools()
    print(f'✅ Connected to AWS Bedrock Agent Gateway')
    print(f'Available tools: {[t[\"name\"] for t in tools]}')

asyncio.run(test())
"
```

Expected output:
```
✅ Connected to AWS Bedrock Agent Gateway
Available tools: ['tool-postgres___postgres_tool', 'tool-vector___vector_tool', 'tool-repl___python_repl_tool', 'tool-tavily___tavily_search']
```

---

## Running the Application

### Step 1: Activate Virtual Environment

```bash
cd /home/tarun/Documents/latest/latest/MCP/project3_multiagent
source venv/bin/activate
```

### Step 2: Set PYTHONPATH

```bash
export PYTHONPATH="/home/tarun/Documents/latest/latest/MCP:$PYTHONPATH"
```

### Step 3: Run the Multi-Agent System

```bash
# Run the main application
python graph4/graph4_main.py
```

### What Happens During Execution:

1. **Graph Building Phase**
   - Initializes LangGraph workflow
   - Compiles all nodes (planner, executor, agents)
   - Prints Mermaid diagram of workflow

2. **Agent Initialization Phase**
   - Connects to AWS Bedrock Agent Gateway (with SigV4 auth)
   - Retrieves available tools via MCP protocol
   - Fetches prompts from Bedrock Prompt Management
   - Builds LangChain agents with tools

3. **Query Execution Phase**
   - Runs example queries defined in `graph4_main.py`
   - Orchestrates multiple agents based on query requirements
   - Returns synthesized results

### Example Output:

```
2025-11-08 10:45:00 | INFO | Building and compiling the workflow graph
2025-11-08 10:45:01 | INFO | Workflow graph compiled successfully
%%{init: {'flowchart': {'curve': 'linear'}}}%%
graph TD;
	__start__([<p>__start__</p>]):::startclass;
	planner([<p>planner</p>]);
	executor([<p>executor</p>]);
	...

2025-11-08 10:45:02 | DEBUG | Building agents...
2025-11-08 10:45:03 | DEBUG | Gateway tools: ['tool-postgres___postgres_tool', ...]
2025-11-08 10:45:05 | INFO | All agents built successfully.

2025-11-08 10:45:05 | INFO | Running example query 2: What are our top 3 customer deals? Chart the deal value for each.
2025-11-08 10:45:06 | DEBUG | Starting run_query with query: 'What are our top 3 customer deals?...'
2025-11-08 10:45:30 | INFO | Processed query: 'What are our top 3 customer deals?...'

[RESULT OUTPUT]
```

---

## Usage Examples

### Example 1: Query Top Customer Deals with Chart

```python
import asyncio
from graph4.graph4_main import run_query

async def main():
    query = "What are our top 3 customer deals? Chart the deal value for each."
    result = await run_query(query)
    print(result)

asyncio.run(main())
```

### Example 2: Research Regulatory Changes for Pending Deals

```python
import asyncio
from graph4.graph4_main import run_query

async def main():
    query = """
    Identify our pending deals, research if they may be experiencing regulatory changes,
    and using the meeting notes for each customer, provide a new value proposition
    for each given the regulatory changes.
    """
    result = await run_query(query)
    print(result)

asyncio.run(main())
```

### Example 3: Custom Agent Selection

```python
import asyncio
from graph4.graph4_main import run_query

async def main():
    # Enable only specific agents
    result = await run_query(
        query="Find data about recent market trends and summarize",
        enabled_agents=["web_researcher", "synthesizer"]
    )
    print(result)

asyncio.run(main())
```

### Example 4: Internal Data Query Only

```python
import asyncio
from graph4.graph4_main import run_query

async def main():
    result = await run_query(
        query="Show me the top deals in Q4 with deal values over $100k",
        enabled_agents=["data_researcher", "synthesizer"]
    )
    print(result)

asyncio.run(main())
```

---

## Project Structure

```
project3_multiagent/
├── graph4/
│   ├── graph.py                      # LangGraph workflow definition
│   ├── graph4_main.py                # Main entry point ⭐
│   ├── ingestion/
│   │   ├── postgres/
│   │   │   ├── load_sales_deals_to_postgres.py
│   │   │   └── data/sales_deals_1000.csv
│   │   └── vector_db/
│   │       ├── upsert_meeting_notes_to_pinecone.py
│   │       └── data/sales_meeting_notes_extra_500.csv
│   └── smoke_test.py
├── components/
│   ├── agents.py                     # Agent definitions
│   ├── nodes.py                      # Workflow nodes (planner, executor, agent nodes)
│   ├── state.py                      # Shared state definition
│   ├── prompts.py                    # Prompt management (AWS Bedrock) ⭐
│   ├── agent_builder.py              # Agent builder logic ⭐
│   ├── tools_builder.py              # Tool builder from MCP Gateway ⭐
│   ├── mcp_client.py                 # MCP client for AWS Gateway ⭐
│   └── sigv4.py                      # AWS SigV4 authentication ⭐
├── mcp/
│   ├── server.py                     # Local MCP server (optional)
│   ├── tools.py                      # Tool definitions (for local server)
│   ├── prompts.py                    # Prompt templates (for local server)
│   └── aws/
│       ├── load_prompts.py           # Store prompts to Bedrock ⭐
│       ├── get_prompt_by_key.py      # Retrieve prompts from Bedrock ⭐
│       ├── lambda_vector_search/     # Lambda for vector search
│       ├── lambda_postgres_sql/      # Lambda for SQL queries
│       └── lambda_repl_tool/         # Lambda for Python REPL
├── configs/
│   └── agent.py                      # Agent configurations & AWS settings ⭐
├── utils/
│   ├── logger.py                     # Logging utilities
│   └── agent.py                      # Agent utility functions
├── requirements_latest.txt           # Python dependencies
└── README.md                         # This file
```

**⭐ = Critical for AWS Bedrock integration**

---

## Troubleshooting

### Issue 1: AWS Authentication Errors

**Problem**: `botocore.exceptions.NoCredentialsError: Unable to locate credentials`

**Solutions**:
```bash
# Configure AWS CLI
aws configure

# OR set environment variables
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_DEFAULT_REGION=us-east-1

# Verify credentials
aws sts get-caller-identity
```

### Issue 2: Gateway Connection Failed

**Problem**: `RuntimeError: MCP HTTP 403: Access Denied`

**Solutions**:
- Verify your AWS credentials have `bedrock-agent:*` permissions
- Check that the GATEWAY_URL is correct in `configs/agent.py`
- Ensure your IAM role/user has access to the specific Agent Gateway
- Test with AWS CLI: `aws bedrock-agent list-agents --region us-east-1`

### Issue 3: Prompt Not Found

**Problem**: `KeyError: Prompt 'web_researcher' not found in Bedrock`

**Solution**:
```bash
# Re-run the prompt loading script
cd mcp/aws
python load_prompts.py

# Verify prompts exist
aws bedrock-agent list-prompts --region us-east-1
```

### Issue 4: Import Errors

**Problem**: `ModuleNotFoundError: No module named 'MCP'`

**Solutions**:
```bash
# Set PYTHONPATH correctly
export PYTHONPATH="/home/tarun/Documents/latest/latest/MCP:$PYTHONPATH"

# OR run from parent directory
cd /home/tarun/Documents/latest/latest/MCP
python -m project3_multiagent.graph4.graph4_main

# OR add to ~/.bashrc permanently
echo 'export PYTHONPATH="/home/tarun/Documents/latest/latest/MCP:$PYTHONPATH"' >> ~/.bashrc
source ~/.bashrc
```

### Issue 5: PostgreSQL Connection Failed

**Problem**: `psycopg2.OperationalError: could not connect to server`

**Solutions**:
```bash
# Check PostgreSQL is running
sudo systemctl status postgresql
sudo systemctl start postgresql

# Verify credentials
psql -U postgres -d postgres -h localhost

# Check .env file has correct values
PGHOST=localhost
PGUSER=postgres
PGPASSWORD=your_actual_password
```

### Issue 6: Pinecone Index Not Found

**Problem**: `pinecone.exceptions.NotFoundException: Index 'meeting-notes-embeddings' not found`

**Solution**:
```bash
# Re-run the ingestion script
cd graph4/ingestion/vector_db
python upsert_meeting_notes_to_pinecone.py

# Verify index exists via Python
python -c "from pinecone import Pinecone; pc = Pinecone(api_key='your_key'); print(pc.list_indexes())"
```

### Issue 7: OpenAI Rate Limits

**Problem**: `openai.error.RateLimitError: Rate limit exceeded`

**Solutions**:
- Check your OpenAI API quota and billing
- Use GPT-4o-mini for testing (lower cost)
- Add retry logic with exponential backoff
- Reduce batch sizes in ingestion scripts

### Issue 8: Chart Generation Fails

**Problem**: `matplotlib backend error` or `GUI window error`

**Solution**:
```bash
# Set headless backend
export MPLBACKEND=Agg

# Verify in Python
python -c "import os; os.environ['MPLBACKEND']='Agg'; import matplotlib.pyplot as plt; print('✅ Matplotlib OK')"
```

### Issue 9: DynamoDB Access Denied

**Problem**: `botocore.exceptions.ClientError: AccessDeniedException`

**Solution**:
- Ensure your IAM policy includes DynamoDB permissions
- Check the table name matches: `prompt_management`
- Verify region is correct

### Issue 10: Tool Call Failures

**Problem**: Tools return errors or empty results

**Debugging Steps**:
```bash
# Test AWS Gateway directly
python -c "
import asyncio
from components.mcp_client import GatewayMCPClient
from configs.agent import GATEWAY_URL

async def test():
    client = GatewayMCPClient(GATEWAY_URL)
    # Test postgres tool
    result = await client.call_tool('tool-postgres___postgres_tool',
                                    {'query': 'SELECT COUNT(*) FROM sales.sales_deals;'})
    print('Postgres result:', result)

asyncio.run(test())
"
```

---

## Development Tips

### Enable Debug Logging

```bash
# In .env file
LOG_LEVEL=DEBUG
```

Or programmatically:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### View Workflow Visualization

The workflow graph is printed as Mermaid syntax. Copy and paste into [Mermaid Live Editor](https://mermaid.live/) to visualize.

### Test Individual Components

**Test Gateway Connection:**
```bash
python -c "
import asyncio
from components.mcp_client import GatewayMCPClient
from configs.agent import GATEWAY_URL
asyncio.run(GatewayMCPClient(GATEWAY_URL).list_tools())
"
```

**Test Prompt Retrieval:**
```bash
python -c "from components.prompts import get_prompt; print(get_prompt('web_researcher'))"
```

**Test Agent Builder:**
```bash
python -c "
from components.agent_builder import build_sync_agent
agent = build_sync_agent('web_researcher', ['tavily-mcp-server___tavily_search'])
print('Agent built:', agent)
"
```

### Monitor AWS Costs

```bash
# Check Bedrock usage
aws ce get-cost-and-usage \
    --time-period Start=2025-11-01,End=2025-11-08 \
    --granularity DAILY \
    --metrics UnblendedCost \
    --filter file://bedrock-filter.json
```

---

## Cost Considerations

### AWS Bedrock Costs
- **Prompt Management**: Free tier available, then minimal storage costs
- **Bedrock Agent Gateway**: Pay per request
- **DynamoDB**: On-demand pricing (minimal for prompt ARN storage)

### Third-Party API Costs
- **OpenAI**: GPT-4o/o3 calls, embeddings
- **Pinecone**: Vector storage and queries
- **Tavily**: Web search API calls

**Tip**: Use GPT-4o-mini for development/testing to reduce costs.

---

## Security Best Practices

1. **Never commit `.env` file** - Add to `.gitignore`
2. **Use AWS IAM roles** instead of hardcoded credentials when possible
3. **Rotate API keys regularly**
4. **Enable SSL** for PostgreSQL in production
5. **Use AWS Secrets Manager** for production credential storage
6. **Limit IAM permissions** to minimum required (principle of least privilege)
7. **Enable AWS CloudTrail** for audit logging
8. **Use VPC endpoints** for Bedrock in production

---

## Performance Optimization

1. **Connection Pooling**: Use `psycopg2.pool` for PostgreSQL
2. **Batch Operations**: Batch Pinecone queries when possible
3. **Caching**: Cache embeddings and frequent queries
4. **Async Operations**: Already implemented throughout
5. **Model Selection**: Use GPT-4o-mini for non-critical tasks
6. **Index Optimization**: Ensure PostgreSQL tables are indexed

---

## Support & Contributing

### Getting Help

1. Check this README's troubleshooting section
2. Review logs with `LOG_LEVEL=DEBUG`
3. Verify all services are running (PostgreSQL, AWS credentials)
4. Test individual components in isolation

### Monitoring

View logs in real-time:
```bash
tail -f application.log
```

---

## License

[Your License Here]

## Contributors

[Your Name/Team]

---

## Quick Start Checklist

- [ ] Python 3.10+ installed
- [ ] AWS CLI configured with valid credentials
- [ ] PostgreSQL installed and running
- [ ] Virtual environment created and activated
- [ ] Dependencies installed from requirements_latest.txt
- [ ] `.env` file created with all API keys
- [ ] PYTHONPATH exported correctly
- [ ] PostgreSQL data loaded (1000 sales deals)
- [ ] Pinecone data loaded (500 meeting notes)
- [ ] Prompts uploaded to AWS Bedrock
- [ ] DynamoDB table created (optional)
- [ ] AWS Gateway connection tested
- [ ] Run `python graph4/graph4_main.py` successfully

---

**Ready to run?**

```bash
cd /home/tarun/Documents/latest/latest/MCP/project3_multiagent
source venv/bin/activate
export PYTHONPATH="/home/tarun/Documents/latest/latest/MCP:$PYTHONPATH"
python graph4/graph4_main.py
```

🚀 **Happy Multi-Agent Orchestrating!**
