# AWS Setup Guide for Multi-Agent Research Assistant

This project uses a **hybrid architecture** where the LangGraph orchestrator runs locally, but leverages AWS Bedrock services for tools and prompt management. Here's the complete setup process using AWS Console.

---

## Table of Contents

1. [Phase 1: AWS IAM Setup](#phase-1-aws-iam-setup)
2. [Phase 2: DynamoDB Setup](#phase-2-dynamodb-setup)
3. [Phase 3: AWS Lambda Functions Setup](#phase-3-aws-lambda-functions-setup)
4. [Phase 4: AWS Bedrock Agent Gateway Setup](#phase-4-aws-bedrock-agent-gateway-setup)
5. [Phase 5: AWS Bedrock Prompt Management Setup](#phase-5-aws-bedrock-prompt-management-setup)
6. [Phase 6: Local Database Setup](#phase-6-local-database-setup)
7. [Phase 7: Testing & Validation](#phase-7-testing--validation)
8. [Phase 8: AWS Cost Optimization](#phase-8-aws-cost-optimization)
9. [Phase 9: Security Hardening](#phase-9-security-hardening)
10. [Architecture Diagram](#architecture-diagram-aws-components)
11. [Quick Setup Checklist](#quick-setup-checklist)

---

## Phase 1: AWS IAM Setup

### Step 1.1: Create IAM Policy for the Project

1. Go to **AWS Console** → **IAM** → **Policies** → **Create Policy**
2. Click on **JSON** tab and paste:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:CreatePrompt",
        "bedrock:GetPrompt",
        "bedrock:ListPrompts",
        "bedrock:UpdatePrompt",
        "bedrock:DeletePrompt",
        "bedrock:CreateAgent",
        "bedrock:GetAgent",
        "bedrock:InvokeAgent",
        "bedrock:InvokeModel",
        "bedrock:ListFoundationModels"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:CreateTable",
        "dynamodb:PutItem",
        "dynamodb:GetItem",
        "dynamodb:UpdateItem",
        "dynamodb:Scan",
        "dynamodb:Query"
      ],
      "Resource": "arn:aws:dynamodb:*:*:table/prompt_management"
    },
    {
      "Effect": "Allow",
      "Action": [
        "lambda:CreateFunction",
        "lambda:UpdateFunctionCode",
        "lambda:InvokeFunction",
        "lambda:GetFunction"
      ],
      "Resource": "arn:aws:lambda:*:*:function:*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "ecr:CreateRepository",
        "ecr:PutImage",
        "ecr:GetAuthorizationToken",
        "ecr:BatchCheckLayerAvailability",
        "ecr:InitiateLayerUpload",
        "ecr:UploadLayerPart",
        "ecr:CompleteLayerUpload",
        "ecr:BatchGetImage",
        "ecr:GetDownloadUrlForLayer",
        "ecr:DescribeRepositories"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:*:*:*"
    }
  ]
}
```

3. Name it: **`MultiAgentResearchAssistantPolicy`**
4. Click **Create Policy**

### Step 1.2: Create IAM User

1. Go to **IAM** → **Users** → **Create User**
2. Username: **`multiagent-research-user`**
3. Attach the policy created above
4. Click **Create User**

### Step 1.3: Create Access Keys

1. Select the user → **Security credentials** tab
2. Click **Create access key**
3. Select **CLI** → Check acknowledgment → **Create**
4. **Download the CSV** or save the keys securely
5. Configure locally:
```bash
aws configure
# Enter Access Key ID
# Enter Secret Access Key
# Region: us-east-1
# Output: json
```

---

## Phase 2: DynamoDB Setup

### Step 2.1: Create DynamoDB Table for Prompt Management

1. Go to **AWS Console** → **DynamoDB** → **Tables** → **Create table**
2. Configuration:
   - **Table name**: `prompt_management`
   - **Partition key**: `prompt_name` (String)
   - **Table settings**: On-demand
3. Click **Create table**
4. Wait for status to be **Active**

---

## Phase 3: AWS Lambda Functions Setup

You need to create 3 Lambda functions for the MCP tools. These will be invoked by the Bedrock Agent Gateway.

### Step 3.1: Create ECR Repositories (for Docker images)

1. Go to **ECR** → **Repositories** → **Create repository**
2. Create 3 repositories:
   - **`lambda-postgres-sql`**
   - **`lambda-vector-search`**
   - **`lambda-repl-tool`**
3. Note down the repository URIs

### Step 3.2: Build and Push Docker Images

For each Lambda function, you'll need to build and push the Docker image:

```bash
cd /home/tarun/Documents/latest/latest/MCP/project3_multiagent

# Authenticate Docker to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin 159669476834.dkr.ecr.us-east-1.amazonaws.com

# Build and push Postgres Lambda
cd mcp/aws/lambda_postgres_sql
docker build -t lambda-postgres-sql .
docker tag lambda-postgres-sql:latest 159669476834.dkr.ecr.us-east-1.amazonaws.com/lambda-postgres-sql:latest
docker push 159669476834.dkr.ecr.us-east-1.amazonaws.com/lambda-postgres-sql:latest

# Build and push Vector Search Lambda
cd ../lambda_vector_search
docker build -t lambda-vector-search .
docker tag lambda-vector-search:latest 159669476834.dkr.ecr.us-east-1.amazonaws.com/lambda-vector-search:latest
docker push 159669476834.dkr.ecr.us-east-1.amazonaws.com/lambda-vector-search:latest

# Build and push REPL Lambda
cd ../lambda_repl_tool
docker build -t lambda-repl-tool .
docker tag lambda-repl-tool:latest 159669476834.dkr.ecr.us-east-1.amazonaws.com/lambda-repl-tool:latest
docker push 159669476834.dkr.ecr.us-east-1.amazonaws.com/lambda-repl-tool:latest
```

### Step 3.3: Create Lambda Execution Role

1. Go to **IAM** → **Roles** → **Create role**
2. Select **AWS Service** → **Lambda**
3. Attach policies:
   - `AWSLambdaBasicExecutionRole`
   - `AmazonDynamoDBFullAccess` (or limited to your table)
4. Name: **`LambdaMCPToolsExecutionRole`**
5. Create role
6. **Note the Role ARN** **arn:aws:iam::159669476834:role/LambdaMCPToolsExecutionRole**

### Step 3.4: Create Lambda Function - Postgres Tool

1. Go to **Lambda** → **Create function**
2. Select **Container image**
3. Configuration:
   - **Function name**: `postgres_tool`
   - **Container image URI**: (Select from ECR: lambda-postgres-sql)
   - **Execution role**: Use existing role → `LambdaMCPToolsExecutionRole`
4. Advanced settings:
   - **Memory**: 512 MB
   - **Timeout**: 30 seconds
5. **Environment variables**:
   - `PGHOST`: `<your-local-or-rds-postgres-host>`
   - `PGPORT`: `5432`
   - `PGDATABASE`: `postgres`
   - `PGUSER`: `postgres`
   - `PGPASSWORD`: `<your-password>`
6. Click **Create function**

### Step 3.5: Create Lambda Function - Vector Search Tool

1. Go to **Lambda** → **Create function**
2. Select **Container image**
3. Configuration:
   - **Function name**: `vector_tool`
   - **Container image URI**: (Select from ECR: lambda-vector-search)
   - **Execution role**: `LambdaMCPToolsExecutionRole`
4. Advanced settings:
   - **Memory**: 1024 MB
   - **Timeout**: 60 seconds
5. **Environment variables**:
   - `PINECONE_API_KEY`: `<your-pinecone-api-key>`
   - `PINECONE_INDEX`: `meeting-notes-embeddings`
   - `PINECONE_ENVIRONMENT`: `us-east-1`
   - `OPENAI_API_KEY`: `<your-openai-key>` (for embeddings)
6. Click **Create function**

### Step 3.6: Create Lambda Function - Python REPL Tool

1. Go to **Lambda** → **Create function**
2. Select **Container image**
3. Configuration:
   - **Function name**: `python_repl_tool`
   - **Container image URI**: (Select from ECR: lambda-repl-tool)
   - **Execution role**: `LambdaMCPToolsExecutionRole`
4. Advanced settings:
   - **Memory**: 512 MB
   - **Timeout**: 60 seconds
5. Click **Create function**

---

## Phase 4: AWS Bedrock Agent Gateway Setup

### Step 4.1: Create Bedrock Agent Gateway (Using AWS Console)

1. Go to **AWS Bedrock** → **Agents** → **Agent Gateways** → **Create Gateway**
2. Configuration:
   - **Gateway name**: `research-assistant-mcp`
   - **Protocol**: MCP (Model Context Protocol)
   - **Region**: us-east-1
3. **Add Tools**:
   - Click **Add tool**
   - Tool 1:
     - **Name**: `postgres_tool`
     - **Lambda function**: Select `postgres_tool`
   - Tool 2:
     - **Name**: `vector_tool`
     - **Lambda function**: Select `vector_tool`
   - Tool 3:
     - **Name**: `python_repl_tool`
     - **Lambda function**: Select `python_repl_tool`
   - Tool 4 (if using managed Tavily):
     - **Name**: `tavily_search`
     - **Type**: Managed tool (if available) OR create another Lambda
4. Click **Create Gateway**
5. **Copy the Gateway URL** (format: `https://<gateway-id>.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp`)

**Note**: If Bedrock Agent Gateway is not available in console, you may need to use AWS CLI or CloudFormation. Check the `mcp/aws/agent_core_gateway_mcp/README.md` file for CLI instructions.

---

## Phase 5: AWS Bedrock Prompt Management Setup

### Step 5.1: Upload Prompts to Bedrock

You'll use the provided Python script, but first ensure local setup is done:

1. **Local Prerequisites**:
```bash
cd /home/tarun/Documents/latest/latest/MCP/project3_multiagent
python3 -m venv venv
source venv/bin/activate
pip install -r requirements_latest.txt
```

2. **Create .env file**:
```bash
cat > .env << 'EOF'
OPENAI_API_KEY=sk-proj-xxxxx
TAVILY_API_KEY=tvly-xxxxx
PINECONE_API_KEY=xxxxx
PINECONE_INDEX=meeting-notes-embeddings
PINECONE_ENVIRONMENT=us-east-1
PGHOST=localhost
PGPORT=5432
PGDATABASE=postgres
PGUSER=postgres
PGPASSWORD=your_password
AWS_REGION=us-east-1
MCP_GATEWAY_URL=<your-gateway-url-from-step-4>
DYNAMODB_TABLE_NAME=prompt_management
EOF
```

3. **Upload prompts to Bedrock**:
```bash
cd mcp/aws
python load_prompts.py
```

Expected output:
```
Prompt 'web_researcher' stored successfully with ARN: arn:aws:bedrock:us-east-1:xxx:prompt/web_researcher
Stored prompt 'web_researcher' and ARN in DynamoDB table 'prompt_management'.
...
```

### Step 5.2: Verify Prompts in Console

1. Go to **AWS Bedrock** → **Prompt Management**
2. You should see:
   - `web_researcher`
   - `data_researcher_prompt`
   - `chart_prompt`
   - `chart_summary_prompt`

---

## Phase 6: AWS RDS PostgreSQL Setup (Recommended)

### Step 6.1: Create RDS PostgreSQL Instance

#### 6.1.1: Create RDS Database

1. Go to **AWS Console** → **RDS** → **Databases** → **Create database**

2. **Engine options**:
   - Engine type: **PostgreSQL**
   - Engine Version: **PostgreSQL 15.x** (or latest)

3. **Templates**:
   - Select **Free tier** (for development/testing)
   - OR **Production** (for production workloads)

4. **Settings**:
   - **DB instance identifier**: `multiagent-research-db`
   - **Master username**: `postgres`
   - **Master password**: Create a strong password (save this securely!)
   - **Confirm password**: Re-enter password

5. **Instance configuration**:
   - **DB instance class**:
     - For free tier: `db.t3.micro` (1 vCPU, 1 GB RAM)
     - For production: `db.t3.small` or higher

6. **Storage**:
   - **Storage type**: General Purpose SSD (gp3)
   - **Allocated storage**: 20 GB (minimum for free tier)
   - **Storage autoscaling**: Enable (recommended)
   - **Maximum storage threshold**: 100 GB

7. **Connectivity**:
   - **Compute resource**: Don't connect to an EC2 compute resource
   - **Network type**: IPv4
   - **Virtual private cloud (VPC)**: Default VPC
   - **DB subnet group**: default
   - **Public access**: **Yes** (required for local access and Lambda access)
   - **VPC security group**: Create new
   - **New VPC security group name**: `multiagent-postgres-sg`
   - **Availability Zone**: No preference

8. **Database authentication**:
   - Select **Password authentication**

9. **Additional configuration** (click to expand):
   - **Initial database name**: `postgres`
   - **DB parameter group**: default.postgres15
   - **Backup retention period**: 7 days (or 1 day for dev)
   - **Enable encryption**: Yes (recommended)
   - **Enable auto minor version upgrade**: Yes

10. Click **Create database**

11. Wait 5-10 minutes for the database to be created (Status: Creating → Available)

#### 6.1.2: Configure Security Group

1. Once RDS instance is **Available**, click on the database name
2. Scroll to **Security** section
3. Click on the **VPC security group** link (e.g., `multiagent-postgres-sg`)

4. In the Security Group page:
   - Click **Edit inbound rules**
   - Click **Add rule**
   - Configure:
     - **Type**: PostgreSQL
     - **Protocol**: TCP
     - **Port**: 5432
     - **Source**:
       - Option 1: **My IP** (for your local machine only)
       - Option 2: **Custom** → `0.0.0.0/0` (allow from anywhere - less secure but needed for Lambda)
   - Click **Save rules**

**Important Security Note**: For production, restrict access to specific IP ranges or use VPC-only access with Lambda inside VPC.

#### 6.1.3: Get RDS Endpoint

1. Go back to **RDS** → **Databases** → Click on `multiagent-research-db`
2. In **Connectivity & security** tab, find:
   - **Endpoint**: `multiagent-research-db.xxxxxxxxxx.us-east-1.rds.amazonaws.com`
   - **Port**: `5432`
3. **Copy the endpoint** - you'll need this for configuration

### Step 6.2: Test Connection from Local Machine

```bash
# Install PostgreSQL client if not already installed
sudo apt update
sudo apt install postgresql-client

# Test connection (replace with your actual endpoint and password)
PGPASSWORD='your_master_password' psql -h multiagent-research-db.xxxxxxxxxx.us-east-1.rds.amazonaws.com -U postgres -d postgres -p 5432

# If successful, you should see:
# psql (15.x)
# Type "help" for help.
# postgres=>

# Test a simple query
\l  # List databases
\q  # Quit
```

If the connection fails, check:
- Security group allows your IP on port 5432
- RDS instance has "Public access" enabled
- You're using the correct endpoint, username, and password

### Step 6.3: Update Project Configuration

#### 6.3.1: Update .env File

```bash
cd /home/tarun/Documents/latest/latest/MCP/project3_multiagent

# Edit .env file with your RDS details
cat > .env << 'EOF'
# OpenAI Configuration
OPENAI_API_KEY=sk-proj-xxxxx

# Tavily Search API Key
TAVILY_API_KEY=tvly-xxxxx

# AWS RDS PostgreSQL Configuration
PGHOST=multiagent-research-db.xxxxxxxxxx.us-east-1.rds.amazonaws.com
PGPORT=5432
PGDATABASE=postgres
PGUSER=postgres
PGPASSWORD=your_master_password

# Pinecone Configuration
PINECONE_API_KEY=xxxxx
PINECONE_INDEX=meeting-notes-embeddings
PINECONE_ENVIRONMENT=us-east-1

# AWS Bedrock Configuration
AWS_REGION=us-east-1
MCP_GATEWAY_URL=https://your-gateway-url.amazonaws.com/mcp
DYNAMODB_TABLE_NAME=prompt_management

# Optional: Logging
LOG_LEVEL=INFO
EOF
```

#### 6.3.2: Update Lambda Environment Variables

1. Go to **Lambda** → **Functions** → **postgres_tool**
2. Click **Configuration** tab → **Environment variables** → **Edit**
3. Update variables:
   - `PGHOST`: `multiagent-research-db.xxxxxxxxxx.us-east-1.rds.amazonaws.com`
   - `PGPORT`: `5432`
   - `PGDATABASE`: `postgres`
   - `PGUSER`: `postgres`
   - `PGPASSWORD`: `your_master_password`
4. Click **Save**

### Step 6.4: Create Database Schema and Load Sales Data

#### 6.4.1: Connect to RDS and Create Schema

```bash
# Set environment variables for easier access
export PGHOST='multiagent-research-db.xxxxxxxxxx.us-east-1.rds.amazonaws.com'
export PGPORT=5432
export PGDATABASE='postgres'
export PGUSER='postgres'
export PGPASSWORD='your_master_password'

# Connect to RDS
psql -h $PGHOST -U $PGUSER -d $PGDATABASE

# In psql, create the sales schema:
CREATE SCHEMA IF NOT EXISTS sales;

# Verify schema was created
\dn

# Exit psql
\q
```

#### 6.4.2: Load Sales Deals Data

```bash
cd /home/tarun/Documents/latest/latest/MCP/project3_multiagent/graph4/ingestion/postgres

# Make sure your .env file is updated with RDS credentials
# Then run the data loader
python load_sales_deals_to_postgres.py
```

Expected output:
```
2025-11-16 10:30:15 | INFO | Loading CSV: ./data/sales_deals_1000.csv
2025-11-16 10:30:15 | INFO | Read 1000 rows from ./data/sales_deals_1000.csv
2025-11-16 10:30:15 | INFO | Ensured table sales.sales_deals exists
2025-11-16 10:30:16 | INFO | ✅ Upserted 1000 rows into sales.sales_deals
```

#### 6.4.3: Verify Data in RDS

```bash
# Connect to RDS
psql -h $PGHOST -U $PGUSER -d $PGDATABASE

# Check the data
SELECT COUNT(*) FROM sales.sales_deals;
# Should return: 1000

# View sample records
SELECT deal_id, customer_name, deal_value, stage FROM sales.sales_deals LIMIT 5;

# Exit
\q
```

### Step 6.5: Setup Pinecone Vector Database

```bash
cd ../vector_db
python upsert_meeting_notes_to_pinecone.py
```

### Step 6.6: RDS Management & Best Practices

#### Monitor RDS Performance

1. Go to **RDS** → **Databases** → `multiagent-research-db`
2. Click **Monitoring** tab to view:
   - CPU Utilization
   - Database connections
   - Read/Write IOPS
   - Storage usage

#### Enable CloudWatch Alarms (Optional but Recommended)

```bash
# Create an alarm for high CPU usage
aws cloudwatch put-metric-alarm \
  --alarm-name multiagent-rds-high-cpu \
  --alarm-description "Alert when RDS CPU exceeds 80%" \
  --metric-name CPUUtilization \
  --namespace AWS/RDS \
  --statistic Average \
  --period 300 \
  --threshold 80 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2 \
  --dimensions Name=DBInstanceIdentifier,Value=multiagent-research-db
```

#### RDS Cost Considerations

**Free Tier Limits** (First 12 months):
- 750 hours/month of db.t3.micro instance
- 20 GB of General Purpose (SSD) storage
- 20 GB of backup storage

**After Free Tier** (Approximate monthly costs):
- db.t3.micro: ~$15-20/month
- 20 GB storage: ~$2.30/month
- Backup storage (beyond 20 GB): ~$0.095/GB/month

**To minimize costs**:
- Stop the instance when not in use (can be stopped for up to 7 days)
- Delete automated backups if not needed
- Use reserved instances for long-term production

#### Stop/Start RDS Instance

```bash
# Stop RDS instance (saves costs when not in use)
aws rds stop-db-instance --db-instance-identifier multiagent-research-db

# Start RDS instance
aws rds start-db-instance --db-instance-identifier multiagent-research-db
```

Or use the console:
1. Go to **RDS** → **Databases**
2. Select `multiagent-research-db`
3. Click **Actions** → **Stop** (or **Start**)

#### Create Database Snapshot (Backup)

1. Go to **RDS** → **Databases** → `multiagent-research-db`
2. Click **Actions** → **Take snapshot**
3. **Snapshot name**: `multiagent-db-backup-YYYY-MM-DD`
4. Click **Take snapshot**

Or via CLI:
```bash
aws rds create-db-snapshot \
  --db-instance-identifier multiagent-research-db \
  --db-snapshot-identifier multiagent-db-backup-2025-11-16
```

#### Troubleshooting RDS Connection Issues

**Issue 1: Connection Timeout**
- Check security group allows inbound traffic on port 5432
- Verify "Public access" is enabled
- Check network/firewall on your local machine

**Issue 2: Authentication Failed**
- Verify username is `postgres`
- Double-check password (no extra spaces)
- Ensure you're connecting to correct endpoint

**Issue 3: Database Does Not Exist**
- Connect without specifying database: `psql -h <endpoint> -U postgres`
- Then create database: `CREATE DATABASE postgres;`

**Issue 4: Lambda Cannot Connect to RDS**
- Ensure Lambda has internet access (NAT Gateway if in VPC)
- Security group allows inbound from Lambda's IP/security group
- Lambda timeout is sufficient (30+ seconds)

#### RDS Connection String Reference

For Python (psycopg2):
```python
import psycopg2

conn = psycopg2.connect(
    host="multiagent-research-db.xxxxxxxxxx.us-east-1.rds.amazonaws.com",
    port=5432,
    database="postgres",
    user="postgres",
    password="your_password"
)
```

For SQLAlchemy:
```python
from sqlalchemy import create_engine

engine = create_engine(
    "postgresql://postgres:your_password@multiagent-research-db.xxxxxxxxxx.us-east-1.rds.amazonaws.com:5432/postgres"
)
```

---

## Phase 7: Testing & Validation

### Step 7.1: Test AWS Connectivity

```bash
cd /home/tarun/Documents/latest/latest/MCP/project3_multiagent

# Test AWS credentials
aws sts get-caller-identity

# Test DynamoDB
aws dynamodb scan --table-name prompt_management --region us-east-1

# Test Lambda functions
aws lambda invoke --function-name postgres_tool --payload '{"query":"SELECT COUNT(*) FROM sales.sales_deals"}' response.json
```

### Step 7.2: Test Gateway Connection

```bash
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

### Step 7.3: Run the Application

```bash
export PYTHONPATH="/home/tarun/Documents/latest/latest/MCP:$PYTHONPATH"
python graph4/graph4_main.py
```

---

## Phase 8: AWS Cost Optimization

1. **Enable AWS Cost Explorer**
2. Set up **Budget Alerts**:
   - Go to **AWS Billing** → **Budgets** → **Create budget**
   - Set monthly limit (e.g., $50)
   - Add email alerts at 80% and 100%

3. **Use Lambda Provisioned Concurrency** only if needed
4. **DynamoDB**: Use on-demand (already configured)
5. **Monitor Bedrock costs**: Check Bedrock usage regularly

---

## Phase 9: Security Hardening

### Step 9.1: Use AWS Secrets Manager

Store sensitive credentials securely:

```bash
# Store OpenAI key
aws secretsmanager create-secret --name multiagent/openai-key --secret-string "sk-proj-xxxxx"

# Store Pinecone key
aws secretsmanager create-secret --name multiagent/pinecone-key --secret-string "xxxxx"

# Store Tavily key
aws secretsmanager create-secret --name multiagent/tavily-key --secret-string "tvly-xxxxx"

# Store PostgreSQL password
aws secretsmanager create-secret --name multiagent/postgres-password --secret-string "your_password"
```

### Step 9.2: Update Lambda Functions to Use Secrets Manager

Add the following policy to Lambda execution role:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue"
      ],
      "Resource": "arn:aws:secretsmanager:us-east-1:*:secret:multiagent/*"
    }
  ]
}
```

### Step 9.3: Additional Security Measures

1. **Enable AWS CloudTrail** for audit logging
2. **VPC Configuration** (production):
   - Place Lambda functions in VPC
   - Use VPC endpoints for Bedrock
   - Secure RDS in private subnet
3. **Rotate API keys regularly**
4. **Enable SSL** for PostgreSQL in production
5. **Limit IAM permissions** to minimum required (principle of least privilege)

---

## Architecture Diagram (AWS Components)

```
┌─────────────────────────────────────────────────────────┐
│  LOCAL MACHINE                                          │
│  └─ LangGraph Orchestrator (graph4_main.py)            │
└────────────────────┬────────────────────────────────────┘
                     │ AWS SigV4 Signed Requests
                     │
┌────────────────────▼────────────────────────────────────┐
│  AWS BEDROCK AGENT GATEWAY                              │
│  (MCP Protocol Endpoint)                                │
│  https://xxx.gateway.bedrock-agentcore.us-east-1.aws... │
└──┬─────────────┬──────────────┬───────────────┬────────┘
   │             │              │               │
   │             │              │               │
   ▼             ▼              ▼               ▼
┌──────┐   ┌──────────┐   ┌─────────┐   ┌──────────┐
│Lambda│   │ Lambda   │   │ Lambda  │   │ Tavily   │
│Post- │   │ Vector   │   │ Python  │   │ (Ext)    │
│gres  │   │ Search   │   │ REPL    │   │          │
└──┬───┘   └────┬─────┘   └─────────┘   └──────────┘
   │            │
   ▼            ▼
┌──────┐   ┌─────────┐
│ RDS  │   │Pinecone │
│Post- │   │ Vector  │
│gres  │   │   DB    │
└──────┘   └─────────┘

┌─────────────────────────────────────────────────────────┐
│  AWS BEDROCK PROMPT MANAGEMENT                          │
│  ├─ web_researcher                                      │
│  ├─ data_researcher_prompt                              │
│  ├─ chart_prompt                                        │
│  └─ chart_summary_prompt                                │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│  DYNAMODB                                               │
│  Table: prompt_management                               │
│  └─ Stores prompt ARN mappings                          │
└─────────────────────────────────────────────────────────┘
```

---

## Quick Setup Checklist

### AWS Setup
- [ ] IAM user created with proper permissions
- [ ] Access keys configured locally (aws configure)
- [ ] DynamoDB table 'prompt_management' created
- [ ] 3 ECR repositories created
- [ ] Docker images built and pushed to ECR
- [ ] Lambda execution role created
- [ ] 3 Lambda functions created (postgres, vector, repl)
- [ ] Bedrock Agent Gateway created with tools
- [ ] Gateway URL copied to .env file
- [ ] Prompts uploaded to Bedrock Prompt Management

### Local Setup
- [ ] Python 3.10+ installed
- [ ] Virtual environment created and activated
- [ ] requirements_latest.txt installed
- [ ] .env file created with all keys
- [ ] PostgreSQL installed/RDS created
- [ ] Sales data loaded (1000 records)
- [ ] Pinecone data loaded (500 notes)
- [ ] PYTHONPATH exported

### Testing
- [ ] AWS credentials tested
- [ ] Gateway connection verified
- [ ] Lambda functions tested
- [ ] Application runs successfully

---

## Troubleshooting Common Issues

### Issue 1: Docker Images Too Large

**Problem**: ECR push takes too long or fails

**Solution**:
```bash
# Use multi-stage builds in Dockerfile
# Remove unnecessary dependencies
# Use slim base images (python:3.10-slim)
```

### Issue 2: Lambda Timeout Errors

**Problem**: Lambda functions timeout during execution

**Solution**:
- Increase timeout to 60 seconds in Lambda configuration
- Optimize database queries
- Add connection pooling
- Check network latency

### Issue 3: Gateway 403 Forbidden

**Problem**: MCP HTTP 403: Access Denied

**Solution**:
- Verify IAM permissions include `bedrock-agent:*`
- Check AWS credentials are correctly configured
- Ensure SigV4 signing is working correctly
- Verify Gateway URL is correct

### Issue 4: Prompt Not Found in Bedrock

**Problem**: KeyError: Prompt 'xxx' not found

**Solution**:
```bash
# Re-upload prompts
cd mcp/aws
python load_prompts.py

# Verify in console
aws bedrock-agent list-prompts --region us-east-1
```

### Issue 5: PostgreSQL Connection from Lambda

**Problem**: Lambda cannot connect to local PostgreSQL

**Solution**:
- Use AWS RDS instead of local PostgreSQL
- OR expose PostgreSQL publicly (not recommended)
- OR use VPC peering/VPN
- Update Lambda environment variables with RDS endpoint

---

## Cost Estimates (Monthly)

### AWS Services
- **Lambda**: ~$5-15 (depending on usage)
- **DynamoDB**: ~$1-5 (on-demand, low usage)
- **Bedrock Agent Gateway**: ~$10-30 (per request pricing)
- **ECR**: ~$1 (storage)
- **RDS t3.micro**: ~$15-20 (if using RDS)
- **CloudTrail**: ~$0-5 (first trail free)

### Third-Party Services
- **OpenAI**: $20-100+ (GPT-4o calls + embeddings)
- **Pinecone**: $0-70 (free tier or starter)
- **Tavily**: $0-20 (depends on search volume)

**Total Estimated Monthly Cost**: $50-250 (varies with usage)

**Tip**: Use GPT-4o-mini for development to reduce costs significantly.

---

## Next Steps

After completing this setup:

1. **Test with sample queries** from the main README.md
2. **Monitor costs** in AWS Cost Explorer
3. **Set up monitoring** with CloudWatch dashboards
4. **Create backups** of DynamoDB table
5. **Document your Gateway URL** and ARNs
6. **Set up CI/CD** for Lambda deployments (optional)
7. **Scale** by adjusting Lambda memory/concurrency

---

## Support Resources

- **AWS Bedrock Documentation**: https://docs.aws.amazon.com/bedrock/
- **LangGraph Documentation**: https://python.langchain.com/docs/langgraph
- **MCP Protocol**: https://spec.modelcontextprotocol.io/
- **Project Issues**: Check the main README.md troubleshooting section

---

## License

[Your License Here]

## Contributors

[Your Name/Team]

---

**Last Updated**: 2025-11-16

---

Ready to run?

```bash
cd /home/tarun/Documents/latest/latest/MCP/project3_multiagent
source venv/bin/activate
export PYTHONPATH="/home/tarun/Documents/latest/latest/MCP:$PYTHONPATH"
python graph4/graph4_main.py
```

🚀 **Happy Multi-Agent Orchestrating with AWS!**
