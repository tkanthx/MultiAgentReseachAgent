# AWS Bedrock AgentCore Gateway Setup Guide

## Problem Summary
You're getting an authentication error because the gateway URL in the README belongs to a different AWS account (107282186797), but you're using account 151973317735.

## Solution: Create Your Own Gateway

### Prerequisites

Before running the setup script, you need:

1. **AWS CLI installed and configured**
   ```bash
   aws --version
   aws configure
   ```

2. **Proper AWS credentials** with permissions for:
   - IAM (create roles and policies)
   - AWS Lambda (list and invoke functions)
   - Bedrock AgentCore (create gateway and targets)
   - CloudWatch Logs

3. **Lambda functions deployed** in your account:
   - `mcp-postgres-tool`
   - `mcp-repl-chart-code-exe-tool`
   - `mcp-vector-db-tool`

### Step 1: Verify Lambda Functions Exist

```bash
# Check if your Lambda functions are deployed
aws lambda list-functions --query 'Functions[?contains(FunctionName, `mcp`)].FunctionName'
```

**Expected output:**
```
[
    "mcp-postgres-tool",
    "mcp-repl-chart-code-exe-tool",
    "mcp-vector-db-tool"
]
```

If these functions don't exist, you need to deploy them first (see Lambda Deployment section below).

### Step 2: Run the Gateway Setup Script

```bash
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/MCP/project3_multiagent/mcp/aws

# Run the setup script
./setup_gateway.sh
```

The script will:
1. ✓ Create IAM role for the gateway
2. ✓ Add Lambda invoke permissions
3. ✓ Add CloudWatch Logs permissions
4. ✓ Create the Bedrock AgentCore Gateway
5. ✓ Create three gateway targets (postgres, python-repl, vector)
6. ✓ Verify the setup
7. ✓ Save configuration to `gateway_config.txt`

### Step 3: Set Environment Variable

After the script completes, it will output your gateway URL. Export it:

```bash
export GATEWAY_URL="https://your-gateway-id.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp"
```

### Step 4: Test the Gateway

Use the provided Python test script:

```bash
# Test postgres tool
python test_gateway.py postgres

# Test python REPL tool
python test_gateway.py python

# Test vector tool
python test_gateway.py vector

# Test all tools
python test_gateway.py all
```

## If Lambda Functions Don't Exist

If your Lambda functions aren't deployed yet, you have two options:

### Option A: Deploy Lambda Functions

You'll need to check the Lambda deployment directory:

```bash
# Look for Lambda function code
ls -la /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/MCP/project3_multiagent/mcp/aws/lambda_*
```

Each Lambda function needs:
- Python code (handler)
- Dependencies packaged
- Deployment via AWS SAM, Serverless, or AWS CLI

Example deployment with AWS CLI:

```bash
# Package and deploy postgres Lambda
cd lambda_postgres_sql
zip -r function.zip .
aws lambda create-function \
  --function-name mcp-postgres-tool \
  --runtime python3.12 \
  --role arn:aws:iam::YOUR_ACCOUNT_ID:role/LambdaExecutionRole \
  --handler app.lambda_handler \
  --zip-file fileb://function.zip
```

### Option B: Use Alternative Gateway Configuration

If you don't have Lambda functions, you can:
1. Use a different MCP server (not Lambda-based)
2. Deploy the Lambda functions first
3. Use direct API calls instead of the gateway

## Troubleshooting

### Issue: "Authentication error - Invalid credentials"

**Cause**: You're using a gateway URL from a different AWS account.

**Solution**: Create your own gateway using `setup_gateway.sh`

### Issue: "Resource not found - Requested gateway does not exist"

**Cause**: The gateway ID doesn't exist in your account.

**Solution**: Run `setup_gateway.sh` to create the gateway.

### Issue: "Gateway creation failed"

**Possible causes:**
1. Insufficient IAM permissions
2. AWS CLI not configured
3. Region mismatch

**Check:**
```bash
aws sts get-caller-identity
aws configure get region
```

### Issue: Lambda function not found

**Cause**: Lambda functions not deployed in your account.

**Solution**: Deploy the Lambda functions first, then run the gateway setup.

### Issue: Role trust policy error

**Cause**: Bedrock AgentCore service not trusted.

**Solution**: The script creates the proper trust policy automatically.

## Architecture

```
┌─────────────────┐
│   Your Client   │
│  (with AWS SigV4│
│  authentication)│
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────┐
│  Bedrock AgentCore Gateway      │
│  (AWS IAM authenticated)        │
└────────┬────────────────────────┘
         │
         ├──────────────────┬──────────────────┐
         ▼                  ▼                  ▼
┌────────────────┐  ┌──────────────┐  ┌────────────┐
│  Lambda:       │  │  Lambda:     │  │  Lambda:   │
│  postgres_tool │  │  python_repl │  │  vector    │
└────────────────┘  └──────────────┘  └────────────┘
         │                  │                  │
         ▼                  ▼                  ▼
    PostgreSQL         Python REPL        Pinecone
```

## Configuration Files Created

After running the setup script, you'll have:

1. **trust-policy.json** - IAM role trust policy
2. **invoke-lambda-policy.json** - Lambda invoke permissions
3. **cw-logs.json** - CloudWatch Logs permissions
4. **gateway_config.txt** - Your gateway configuration

## Security Best Practices

1. **Use least-privilege IAM policies**
   - Only grant permissions needed for your Lambda functions
   - Scope Lambda invoke permissions to specific functions

2. **Enable CloudWatch Logs**
   - Monitor gateway usage
   - Track errors and authentication attempts

3. **Rotate credentials regularly**
   - Update AWS access keys periodically
   - Use IAM roles instead of access keys when possible

4. **Use AWS Secrets Manager**
   - Store database credentials
   - Store API keys (OpenAI, Pinecone)

## Next Steps

After successful setup:

1. ✓ Gateway is created and active
2. ✓ Targets are configured
3. ✓ Test all tools work correctly
4. ✓ Integrate with your multi-agent system
5. ✓ Monitor CloudWatch Logs for any issues

## Reference Commands

```bash
# Check gateway status
aws bedrock-agentcore-control get-gateway \
  --region us-east-1 \
  --gateway-identifier YOUR_GATEWAY_ID

# List all targets
aws bedrock-agentcore-control list-gateway-targets \
  --region us-east-1 \
  --gateway-identifier YOUR_GATEWAY_ID

# Update gateway configuration
aws bedrock-agentcore-control update-gateway \
  --region us-east-1 \
  --gateway-identifier YOUR_GATEWAY_ID \
  --role-arn YOUR_NEW_ROLE_ARN

# Delete gateway (if needed)
aws bedrock-agentcore-control delete-gateway \
  --region us-east-1 \
  --gateway-identifier YOUR_GATEWAY_ID
```

## Support

For issues:
1. Check AWS CloudWatch Logs for gateway errors
2. Verify Lambda function permissions
3. Confirm AWS CLI is properly configured
4. Review IAM role trust relationships

---
**Created**: November 22, 2025
**Last Updated**: November 22, 2025
