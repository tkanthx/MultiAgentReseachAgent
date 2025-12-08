# Prompts Management Setup - Documentation

## Overview
This document describes the setup and configuration of the AWS Bedrock Prompt Management system for the multi-agent research project.

## Date
November 22, 2025

## Tasks Completed

### 1. Environment Setup
- Activated the Python virtual environment located at `/mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/.venv`
- Configured environment variables for API keys (OpenAI, LangSmith, Tavily)

### 2. Code Fixes and Updates

#### a. Fixed LangChain Import Errors
**Issue**: Old import statements were incompatible with the newer version of LangChain.

**Files Modified**:
1. `/MCP/project3_multiagent/components/prompts.py` (line 6)
2. `/MCP/project3_multiagent/components/state.py` (line 3)

**Changes Made**:
```python
# OLD (deprecated)
from langchain.schema import HumanMessage, SystemMessage, BaseMessage

# NEW (current)
from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage
```

#### b. Fixed Import Path Error
**Issue**: Incorrect import path for `DATA_RESEARCHER_PROMPT`

**File Modified**: `/MCP/project3_multiagent/components/prompts.py` (line 244)

**Changes Made**:
```python
# OLD (incorrect)
from prompts import DATA_RESEARCHER_PROMPT

# NEW (correct)
from MCP.project3_multiagent.mcp.prompts import DATA_RESEARCHER_PROMPT
```

### 3. Dependency Installation

Installed the following Python packages to the virtual environment:

1. **boto3** (v1.41.2)
   - AWS SDK for Python
   - Required for Bedrock and DynamoDB operations
   - Dependencies: botocore, jmespath, s3transfer

2. **mcp** (v1.22.0)
   - Model Context Protocol package
   - Required for MCP types and functionality
   - Dependencies: jsonschema, cryptography

### 4. DynamoDB Table Setup

#### Created Setup Script
**File**: `/MCP/project3_multiagent/mcp/aws/setup_dynamodb_table.py`

**Purpose**: Automates the creation of a DynamoDB table for storing prompt ARNs

**Table Configuration**:
- **Table Name**: `prompt_management`
- **Primary Key**: `prompt_name` (String, Partition Key)
- **Billing Mode**: PAY_PER_REQUEST (On-demand)
- **Region**: us-east-1
- **ARN**: `arn:aws:dynamodb:us-east-1:151973317735:table/prompt_management`

**Features**:
- Checks if table already exists before creating
- Waits for table to become active
- Provides detailed status information
- Error handling for common issues

### 5. Prompt Loading to AWS Bedrock

#### Successfully Loaded Prompts
**Script**: `/MCP/project3_multiagent/mcp/aws/load_prompts.py`

**Prompts Loaded**:

1. **web_researcher**
   - ARN: `arn:aws:bedrock:us-east-1:151973317735:prompt/1MAT9WRVEH`
   - Purpose: Research agent prompt for web searches
   - Status: Already existed, reused existing ARN

2. **chart_prompt**
   - ARN: `arn:aws:bedrock:us-east-1:151973317735:prompt/YV1L7KXY5R`
   - Purpose: Code-writing agent for chart generation
   - Features: Headless matplotlib backend, Lambda-safe operations

3. **chart_summary_prompt**
   - ARN: `arn:aws:bedrock:us-east-1:151973317735:prompt/SRL8CX0WGE`
   - Purpose: Image caption generation for charts
   - Output: Concise 3-sentence summaries

4. **data_researcher_prompt**
   - ARN: `arn:aws:bedrock:us-east-1:151973317735:prompt/U18D1ECE40`
   - Purpose: Data research agent prompt
   - Data Sources: Postgres and Pinecone vector store

## Architecture

### Prompt Storage Flow
```
Local Python Code
    ↓
store_all_prompts()
    ↓
AWS Bedrock Prompt Management (us-east-1)
    ↓
DynamoDB Table (prompt_management)
    - Stores: prompt_name → ARN mapping
```

### Prompt Retrieval Flow
```
Application Code
    ↓
get_prompt(prompt_key)
    ↓
Query DynamoDB for ARN
    ↓
Fetch from Bedrock using ARN
    ↓
Return prompt text
```

## Code Structure

### Key Functions

#### `store_prompt(prompt_key, prompt_text, description, model_id)`
**Location**: `/MCP/project3_multiagent/components/prompts.py:253`

**Purpose**: Store a single prompt in Bedrock and DynamoDB

**Parameters**:
- `prompt_key`: Unique identifier for the prompt
- `prompt_text`: The actual prompt content
- `description`: Human-readable description
- `model_id`: Default model for the prompt (default: amazon.titan-text-express-v1)

**Returns**: ARN of the created prompt

**Error Handling**:
- Handles `ConflictException` if prompt already exists
- Retrieves existing ARN instead of failing

#### `store_all_prompts(model_id)`
**Location**: `/MCP/project3_multiagent/components/prompts.py:336`

**Purpose**: Batch store all defined prompts

**Process**:
1. Defines dictionary of all prompts
2. Iterates through each prompt
3. Calls `store_prompt()` for each entry
4. Stores results in DynamoDB

#### `get_prompt(prompt_key)`
**Location**: `/MCP/project3_multiagent/components/prompts.py:421`

**Purpose**: Retrieve a prompt from Bedrock

**Parameters**:
- `prompt_key`: Name of the prompt to retrieve

**Returns**: The prompt text as a string

**Process**:
1. Query DynamoDB for ARN (if table configured)
2. Fetch prompt from Bedrock using ARN
3. Extract text from first variant
4. Return prompt content

## AWS Resources Created

### Bedrock Prompts
- **Service**: AWS Bedrock Prompt Management
- **Region**: us-east-1
- **Account**: 151973317735
- **Total Prompts**: 4
- **Model**: amazon.titan-text-express-v1

### DynamoDB Table
- **Service**: Amazon DynamoDB
- **Table Name**: prompt_management
- **Region**: us-east-1
- **Account**: 151973317735
- **Billing**: On-demand (PAY_PER_REQUEST)
- **Items**: 4 (one per prompt)

## Required AWS Permissions

### Bedrock Permissions
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock-agent:CreatePrompt",
        "bedrock-agent:GetPrompt",
        "bedrock-agent:ListPrompts"
      ],
      "Resource": "*"
    }
  ]
}
```

### DynamoDB Permissions
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:CreateTable",
        "dynamodb:DescribeTable",
        "dynamodb:PutItem",
        "dynamodb:GetItem"
      ],
      "Resource": "arn:aws:dynamodb:us-east-1:151973317735:table/prompt_management"
    }
  ]
}
```

## Configuration Files

### Environment Variables (.env)
```bash
OPENAI_API_KEY=sk-proj-...
LANGSMITH_API_KEY=lsv2_pt_...
TAVILY_API_KEY=tvly-dev-...
```

### AWS Credentials
- Credentials found in: `~/.aws/credentials`
- Region configured: us-east-1

## Usage Examples

### Loading Prompts to Bedrock
```bash
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest

# Set environment variables
export OPENAI_API_KEY="..."
export PYTHONPATH=/mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest

# Run the load script
/path/to/.venv/bin/python3 MCP/project3_multiagent/mcp/aws/load_prompts.py
```

### Creating DynamoDB Table
```bash
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest

# Run the setup script
/path/to/.venv/bin/python3 MCP/project3_multiagent/mcp/aws/setup_dynamodb_table.py
```

### Retrieving a Prompt in Code
```python
from MCP.project3_multiagent.components.prompts import get_prompt

# Get a prompt by name
web_researcher_prompt = get_prompt("web_researcher")
chart_prompt = get_prompt("chart_prompt")
```

## Troubleshooting

### Common Issues and Solutions

#### 1. ModuleNotFoundError: No module named 'langchain.schema'
**Solution**: Update imports to use `langchain_core.messages` instead of `langchain.schema`

#### 2. ModuleNotFoundError: No module named 'boto3'
**Solution**: Install boto3: `pip install boto3`

#### 3. ModuleNotFoundError: No module named 'mcp'
**Solution**: Install mcp: `pip install mcp`

#### 4. ResourceNotFoundException (DynamoDB)
**Solution**: Run `setup_dynamodb_table.py` to create the table first

#### 5. OpenAI API Key Error
**Solution**: Ensure OPENAI_API_KEY is set in environment or .env file

#### 6. AWS Credentials Not Found
**Solution**: Configure AWS CLI credentials: `aws configure`

## Next Steps

### Potential Improvements
1. Add versioning for prompts in Bedrock
2. Implement prompt update functionality
3. Add prompt validation before upload
4. Create CLI tool for prompt management
5. Add unit tests for prompt storage/retrieval
6. Implement prompt rollback capability
7. Add monitoring and logging for prompt usage

### Integration Points
- Multi-agent system uses these prompts for agent initialization
- Prompts can be updated centrally without code changes
- DynamoDB enables fast prompt lookup by name
- Bedrock provides version control and variant management

## References

- **AWS Bedrock Documentation**: https://docs.aws.amazon.com/bedrock/
- **LangChain Documentation**: https://python.langchain.com/
- **DynamoDB Documentation**: https://docs.aws.amazon.com/dynamodb/

## Contact
For questions or issues, refer to the project documentation or contact the development team.

---
**Last Updated**: November 22, 2025
**Author**: Claude Code Assistant
**Project**: Multi-Agent Research System
