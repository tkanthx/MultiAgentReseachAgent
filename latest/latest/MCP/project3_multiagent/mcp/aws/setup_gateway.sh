#!/bin/bash
# Script to setup AWS Bedrock AgentCore Gateway for MCP tools
# This creates the IAM role, gateway, and targets for Lambda-backed MCP tools

set -e

# Configuration
REGION="us-east-1"
GATEWAY_NAME="research-assistant-mcp"
ROLE_NAME="BedrockAgentCoreGatewayRole"

echo "=========================================="
echo "AWS Bedrock AgentCore Gateway Setup"
echo "=========================================="
echo ""

# Get current AWS account ID
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "AWS Account ID: $ACCOUNT_ID"
echo "Region: $REGION"
echo ""

# Step 1: Create Trust Policy
echo "Step 1: Creating trust policy..."
cat > trust-policy.json <<'JSON'
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "GatewayAssumeRolePolicy",
    "Effect": "Allow",
    "Principal": { "Service": "bedrock-agentcore.amazonaws.com" },
    "Action": "sts:AssumeRole"
  }]
}
JSON
echo "✓ Trust policy created"

# Step 2: Create IAM Role
echo ""
echo "Step 2: Creating IAM role..."
if aws iam get-role --role-name "$ROLE_NAME" 2>/dev/null; then
    echo "ℹ Role '$ROLE_NAME' already exists"
else
    aws iam create-role \
      --role-name "$ROLE_NAME" \
      --assume-role-policy-document file://trust-policy.json
    echo "✓ Role created"
fi

ROLE_ARN="arn:aws:iam::${ACCOUNT_ID}:role/${ROLE_NAME}"
echo "Role ARN: $ROLE_ARN"

# Step 3: Add Lambda invoke permissions
echo ""
echo "Step 3: Adding Lambda invoke permissions..."
cat > invoke-lambda-policy.json <<JSON
{
  "Version":"2012-10-17",
  "Statement":[
    {
      "Effect":"Allow",
      "Action":[ "lambda:InvokeFunction" ],
      "Resource":[
        "arn:aws:lambda:${REGION}:${ACCOUNT_ID}:function:mcp-postgres-tool",
        "arn:aws:lambda:${REGION}:${ACCOUNT_ID}:function:mcp-repl-chart-code-exe-tool",
        "arn:aws:lambda:${REGION}:${ACCOUNT_ID}:function:mcp-vector-db-tool"
      ]
    }
  ]
}
JSON

aws iam put-role-policy \
  --role-name "$ROLE_NAME" \
  --policy-name AllowInvokeLambdaTools \
  --policy-document file://invoke-lambda-policy.json
echo "✓ Lambda invoke permissions added"

# Step 4: Add CloudWatch Logs permissions
echo ""
echo "Step 4: Adding CloudWatch Logs permissions..."
cat > cw-logs.json <<'JSON'
{
  "Version":"2012-10-17",
  "Statement":[{
    "Effect":"Allow",
    "Action":[
      "logs:CreateLogGroup",
      "logs:CreateLogStream",
      "logs:PutLogEvents"
    ],
    "Resource":"*"
  }]
}
JSON

aws iam put-role-policy \
  --role-name "$ROLE_NAME" \
  --policy-name AllowCloudWatchLogs \
  --policy-document file://cw-logs.json
echo "✓ CloudWatch Logs permissions added"

# Step 5: Create Gateway
echo ""
echo "Step 5: Creating Bedrock AgentCore Gateway..."
echo "This may take a few moments..."

GATEWAY_RESPONSE=$(aws bedrock-agentcore-control create-gateway \
  --region "$REGION" \
  --name "$GATEWAY_NAME" \
  --authorizer-type AWS_IAM \
  --protocol-type MCP \
  --role-arn "$ROLE_ARN" \
  --protocol-configuration '{
    "mcp": {
      "supportedVersions": ["2025-03-26"],
      "instructions": "AgentCore MCP Gateway for Lambda-backed tools"
    }
  }' 2>&1)

if echo "$GATEWAY_RESPONSE" | grep -q "error"; then
    echo "❌ Error creating gateway:"
    echo "$GATEWAY_RESPONSE"
    exit 1
fi

GATEWAY_ID=$(echo "$GATEWAY_RESPONSE" | jq -r '.gatewayId')
GATEWAY_URL=$(echo "$GATEWAY_RESPONSE" | jq -r '.gatewayUrl')

echo "✓ Gateway created successfully"
echo ""
echo "Gateway ID: $GATEWAY_ID"
echo "Gateway URL: $GATEWAY_URL"
echo ""
echo "Waiting for gateway to become active..."
sleep 5

# Step 6: Create Gateway Targets (Lambda tools)
echo ""
echo "Step 6: Creating gateway targets..."

# Target 1: Postgres Tool
echo ""
echo "Creating target: tool-postgres..."
aws bedrock-agentcore-control create-gateway-target \
  --region "$REGION" \
  --gateway-identifier "$GATEWAY_ID" \
  --name "tool-postgres" \
  --description "Lambda target for postgres_tool" \
  --target-configuration "{
    \"mcp\": {
      \"lambda\": {
        \"lambdaArn\": \"arn:aws:lambda:${REGION}:${ACCOUNT_ID}:function:mcp-postgres-tool\",
        \"toolSchema\": {
          \"inlinePayload\": [{
            \"name\": \"postgres_tool\",
            \"description\": \"Run a SQL query against Postgres and return rows/rowcount.\",
            \"inputSchema\": {
              \"type\": \"object\",
              \"properties\": { \"query\": { \"type\": \"string\", \"description\": \"SQL statement\" } },
              \"required\": [\"query\"]
            }
          }]
        }
      }
    }
  }" \
  --credential-provider-configurations "[
    {
      \"credentialProviderType\": \"GATEWAY_IAM_ROLE\"
    }
  ]" > /dev/null
echo "✓ tool-postgres created"

# Target 2: Python REPL Tool
echo ""
echo "Creating target: tool-python-repl..."
aws bedrock-agentcore-control create-gateway-target \
  --region "$REGION" \
  --gateway-identifier "$GATEWAY_ID" \
  --name "tool-python-repl" \
  --description "Lambda target for python_repl_tool" \
  --target-configuration "{
    \"mcp\": {
      \"lambda\": {
        \"lambdaArn\": \"arn:aws:lambda:${REGION}:${ACCOUNT_ID}:function:mcp-repl-chart-code-exe-tool\",
        \"toolSchema\": {
          \"inlinePayload\": [
            {
              \"name\": \"python_repl_tool\",
              \"description\": \"Execute Python code snippets\",
              \"inputSchema\": {
                \"type\": \"object\",
                \"properties\": {
                  \"code\": { \"type\": \"string\", \"description\": \"Python code\" }
                },
                \"required\": [\"code\"]
              }
            }
          ]
        }
      }
    }
  }" \
  --credential-provider-configurations "[
    {
      \"credentialProviderType\": \"GATEWAY_IAM_ROLE\"
    }
  ]" > /dev/null
echo "✓ tool-python-repl created"

# Target 3: Vector Tool
echo ""
echo "Creating target: tool-vector..."
aws bedrock-agentcore-control create-gateway-target \
  --region "$REGION" \
  --gateway-identifier "$GATEWAY_ID" \
  --name "tool-vector" \
  --description "Lambda target for vector_tool" \
  --target-configuration "{
    \"mcp\": {
      \"lambda\": {
        \"lambdaArn\": \"arn:aws:lambda:${REGION}:${ACCOUNT_ID}:function:mcp-vector-db-tool\",
        \"toolSchema\": {
          \"inlinePayload\": [
            {
              \"name\": \"vector_tool\",
              \"description\": \"Semantic search via Pinecone + OpenAI\",
              \"inputSchema\": {
                \"type\": \"object\",
                \"properties\": {
                  \"query\": { \"type\": \"string\", \"description\": \"Natural language query\" }
                },
                \"required\": [\"query\"]
              }
            }
          ]
        }
      }
    }
  }" \
  --credential-provider-configurations "[
    {
      \"credentialProviderType\": \"GATEWAY_IAM_ROLE\"
    }
  ]" > /dev/null
echo "✓ tool-vector created"

# Step 7: Verify setup
echo ""
echo "Step 7: Verifying gateway setup..."
sleep 3

GATEWAY_STATUS=$(aws bedrock-agentcore-control get-gateway \
  --region "$REGION" \
  --gateway-identifier "$GATEWAY_ID" \
  --query 'status' --output text)

echo "Gateway Status: $GATEWAY_STATUS"

# List targets
echo ""
echo "Gateway Targets:"
aws bedrock-agentcore-control list-gateway-targets \
  --region "$REGION" \
  --gateway-identifier "$GATEWAY_ID" \
  --query 'targetSummaries[*].[name,status]' \
  --output table

# Final summary
echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Gateway URL:"
echo "$GATEWAY_URL"
echo ""
echo "To use the gateway, export the URL:"
echo "export GATEWAY_URL=\"$GATEWAY_URL\""
echo ""
echo "Test with the Python script:"
echo "python test_gateway.py postgres"
echo ""
echo "Gateway configuration saved to gateway_config.txt"

# Save configuration
cat > gateway_config.txt <<EOF
Gateway Configuration
=====================
Gateway ID: $GATEWAY_ID
Gateway URL: $GATEWAY_URL
Account ID: $ACCOUNT_ID
Region: $REGION
Role ARN: $ROLE_ARN

Targets:
- tool-postgres
- tool-python-repl
- tool-vector

Created: $(date)
EOF

echo ""
echo "Note: It may take a few minutes for all targets to become ACTIVE."
