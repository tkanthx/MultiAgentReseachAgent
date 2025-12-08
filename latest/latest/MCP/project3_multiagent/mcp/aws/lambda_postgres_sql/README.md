# 0 Create ECR REPO
aws ecr create-repository --repository-name lambda_mcp_postgres_tool --region us-east-1 || true

# 1 Remove old image (optional, to start fresh)
docker rmi lambda_postgres_sql:latest || true

# 2 Build from scratch with no cache
docker buildx build --platform linux/amd64 --output type=docker --provenance=false -t lambda_postgres_sql:latest --no-cache .

# 3 Test locally[Optional]
docker run -p 8080:8080 lambda_postgres_sql:latest

# 4 Tag for ECR (replace with your account + region)
docker tag lambda_postgres_sql:latest 151973317735.dkr.ecr.us-east-1.amazonaws.com/lambda_mcp_postgres_tool:latest

# 5 Push to ECR
aws ecr get-login-password --region us-east-1 \
  | docker login --username AWS --password-stdin 151973317735.dkr.ecr.us-east-1.amazonaws.com

docker push 151973317735.dkr.ecr.us-east-1.amazonaws.com/lambda_mcp_postgres_tool:latest

aws lambda create-function \
  --function-name mcp-postgres-tool \
  --package-type Image \
  --code ImageUri=107282186797.dkr.ecr.us-east-1.amazonaws.com/lambda_mcp_postgres_tool:latest \
  --role arn:aws:iam::107282186797:role/lambda-mcp-postgres-sql-role \
  --architectures x86_64 \
  --timeout 30 --memory-size 512 \
  --image-config '{"Command":["app.handler"]}'