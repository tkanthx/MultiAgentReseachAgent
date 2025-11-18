#Install AWS CLI
https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html
brew install awscli -- Mac
# Ensure you have latest version installed in your system
# trust policy (Gateway assumes this role)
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

aws iam create-role \
  --role-name BedrockAgentCoreGatewayRole \
  --assume-role-policy-document file://trust-policy.json

cat > invoke-lambda-policy.json <<'JSON'
{
  "Version":"2012-10-17",
  "Statement":[
    {
      "Effect":"Allow",
      "Action":[ "lambda:InvokeFunction" ],
      "Resource":[
        "arn:aws:lambda:us-east-1:107282186797:function:mcp-postgres-tool",
        "arn:aws:lambda:us-east-1:107282186797:function:mcp-repl-chart-code-exe-tool",
        "arn:aws:lambda:us-east-1:107282186797:function:mcp-vector-db-tool"
      ]
    }
  ]
}
JSON

aws iam put-role-policy \
  --role-name BedrockAgentCoreGatewayRole \
  --policy-name AllowInvokeLambdaTools \
  --policy-document file://invoke-lambda-policy.json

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
  --role-name BedrockAgentCoreGatewayRole \
  --policy-name AllowCloudWatchLogs \
  --policy-document file://cw-logs.json


/opt/homebrew/bin/aws bedrock-agentcore-control create-gateway \
  --region us-east-1 \
  --name "research-assistant-mcp" \
  --authorizer-type AWS_IAM \
  --protocol-type MCP \
  --role-arn "arn:aws:iam::107282186797:role/BedrockAgentCoreGatewayRole" \
  --protocol-configuration '{
    "mcp": {
      "supportedVersions": ["2025-03-26"],
      "instructions": "AgentCore MCP Gateway for Lambda-backed tools"
    }
}'

######## Response
{
    "gatewayArn": "arn:aws:bedrock-agentcore:us-east-1:107282186797:gateway/research-assistant-mcp-qpbc6fwjmn",
    "gatewayId": "research-assistant-mcp-qpbc6fwjmn",
    "gatewayUrl": "https://research-assistant-mcp-qpbc6fwjmn.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp",
    "createdAt": "2025-10-15T07:06:25.414561+00:00",
    "updatedAt": "2025-10-15T07:06:25.414571+00:00",
    "status": "CREATING",
    "name": "research-assistant-mcp",
    "roleArn": "arn:aws:iam::107282186797:role/BedrockAgentCoreGatewayRole",
    "protocolType": "MCP",
    "protocolConfiguration": {
        "mcp": {
            "supportedVersions": [
                "2025-03-26"
            ],
            "instructions": "AgentCore MCP Gateway for Lambda-backed tools"
        }
    },
    "authorizerType": "AWS_IAM",
    "workloadIdentityDetails": {}
}

/opt/homebrew/bin/aws bedrock-agentcore-control get-gateway \
  --region us-east-1 \
  --gateway-identifier "research-assistant-mcp-qpbc6fwjmn" \
  --query '{id:gatewayId,status:status}'


##### Lambda 1
/opt/homebrew/bin/aws bedrock-agentcore-control create-gateway-target \
  --region us-east-1 \
  --gateway-identifier "research-assistant-mcp-noeiqjupep" \
  --name "tool-postgres" \
  --description "Lambda target for postgres_tool" \
  --target-configuration "{
    \"mcp\": {
      \"lambda\": {
        \"lambdaArn\": \"arn:aws:lambda:us-east-1:107282186797:function:mcp-postgres-tool\",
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
  ]"

#### Response 
{
    "gatewayArn": "arn:aws:bedrock-agentcore:us-east-1:107282186797:gateway/research-assistant-mcp-qpbc6fwjmn",
    "targetId": "JAVU1NMMAW",
    "createdAt": "2025-10-15T07:28:00.174263+00:00",
    "updatedAt": "2025-10-15T07:28:00.174273+00:00",
    "status": "CREATING",
    "name": "tool-postgres",
    "description": "Lambda target for postgres_tool",
    "targetConfiguration": {
        "mcp": {
            "lambda": {
                "lambdaArn": "arn:aws:lambda:us-east-1:107282186797:function:mcp-postgres-tool",
                "toolSchema": {
                    "inlinePayload": [
                        {
                            "name": "postgres_tool",
                            "description": "Run a SQL query against Postgres and return rows/rowcount.",
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "query": {
                                        "type": "string",
                                        "description": "SQL statement"
                                    }
                                },
                                "required": [
                                    "query"
                                ]
                            }
                        }
                    ]
                }
            }
        }
    },
    "credentialProviderConfigurations": [
        {
            "credentialProviderType": "GATEWAY_IAM_ROLE"
        }
    ]
}

#### Lambda 2
# Create python_repl tool target
/opt/homebrew/bin/aws bedrock-agentcore-control create-gateway-target \
  --region us-east-1 \
  --gateway-identifier "research-assistant-mcp-noeiqjupep" \
  --name "tool-python-repl" \
  --description "Lambda target for python_repl_tool" \
  --target-configuration "{
    \"mcp\": {
      \"lambda\": {
        \"lambdaArn\": \"arn:aws:lambda:us-east-1:107282186797:function:mcp-repl-chart-code-exe-tool\",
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
  ]"

######  Response
{
    "gatewayArn": "arn:aws:bedrock-agentcore:us-east-1:107282186797:gateway/research-assistant-mcp-qpbc6fwjmn",
    "targetId": "PXFRWTENCI",
    "createdAt": "2025-10-15T07:34:15.175077+00:00",
    "updatedAt": "2025-10-15T07:34:15.175088+00:00",
    "status": "CREATING",
    "name": "tool-python-repl",
    "description": "Lambda target for python_repl_tool",
    "targetConfiguration": {
        "mcp": {
            "lambda": {
                "lambdaArn": "arn:aws:lambda:us-east-1:107282186797:function:mcp-repl-chart-code-exe-tool",
                "toolSchema": {
                    "inlinePayload": [
                        {
                            "name": "python_repl_tool",
                            "description": "Execute Python code snippets",
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "code": {
                                        "type": "string",
                                        "description": "Python code"
                                    }
                                },
                                "required": [
                                    "code"
                                ]
                            }
                        }
                    ]
                }
            }
        }
    },
    "credentialProviderConfigurations": [
        {
            "credentialProviderType": "GATEWAY_IAM_ROLE"
        }
    ]
}


# Lambda 3
# Create vector tool target
/opt/homebrew/bin/aws bedrock-agentcore-control create-gateway-target \
  --region us-east-1 \
  --gateway-identifier "research-assistant-mcp-noeiqjupep" \
  --name "tool-vector" \
  --description "Lambda target for vector_tool" \
  --target-configuration "{
    \"mcp\": {
      \"lambda\": {
        \"lambdaArn\": \"arn:aws:lambda:us-east-1:107282186797:function:mcp-vector-db-tool\",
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
  ]"

/opt/homebrew/bin/aws bedrock-agentcore-control get-gateway --region us-east-1 --gateway-identifier research-assistant-mcp-qpbc6fwjmn

/opt/homebrew/bin/aws bedrock-agentcore-control list-gateway-targets --region us-east-1 --gateway-identifier research-assistant-mcp-qpbc6fwjmn
########################
# Replace with your gateway URL
export GATEWAY_URL="https://research-assistant-mcp-qpbc6fwjmn.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp"

# Example: call postgres_tool via Gateway
curl -X POST "$GATEWAY_URL" \
  -H "Content-Type: application/json" \
  -d '{
    "target": "tool-postgres",
    "input": { "query": "SELECT 1" }
  }' | jq .

# Example: call python_repl_tool
curl -X POST "$GATEWAY_URL" \
  -H "Content-Type: application/json" \
  -d '{
    "target": "tool-python-repl",
    "input": { "code": "print(2+3)" }
  }' | jq .

# Example: call vector_tool
curl -X POST "$GATEWAY_URL" \
  -H "Content-Type: application/json" \
  -d '{
    "target": "tool-vector",
    "input": { "query": "How to improve customer satisfaction?" }
  }' | jq .