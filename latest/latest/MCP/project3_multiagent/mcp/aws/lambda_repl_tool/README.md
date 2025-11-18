# 0 Create ECR REPO
aws ecr create-repository --repository-name lambda_repl_chart_code_exe_tool --region us-east-1 || true

# 1 Remove old image (optional, to start fresh)
docker rmi lambda_repl_chart_code_exe_tool:latest || true

# 2 Build from scratch with no cache
docker buildx build --platform linux/amd64 --output type=docker --provenance=false -t lambda_repl_chart_code_exe_tool:latest --no-cache .

# 3 Test locally[Optional]
docker run -p 8080:8080 lambda_repl_chart_code_exe_tool:latest

# 4 Tag for ECR (replace with your account + region)
docker tag lambda_repl_chart_code_exe_tool:latest 107282186797.dkr.ecr.us-east-1.amazonaws.com/lambda_repl_chart_code_exe_tool:latest

# 5 Push to ECR
aws ecr get-login-password --region us-east-1 \
  | docker login --username AWS --password-stdin 107282186797.dkr.ecr.us-east-1.amazonaws.com

docker push 107282186797.dkr.ecr.us-east-1.amazonaws.com/lambda_repl_chart_code_exe_tool:latest

aws lambda create-function \
  --function-name mcp-repl-chart-code-exe-tool \
  --package-type Image \
  --code ImageUri=107282186797.dkr.ecr.us-east-1.amazonaws.com/lambda_repl_chart_code_exe_tool:latest \
  --role arn:aws:iam::107282186797:role/lambda-mcp-postgres-sql-role \
  --architectures x86_64 \
  --timeout 30 --memory-size 512 \
  --image-config '{"Command":["app.handler"]}'

Test Lambda with below code.
{
  "code": "import os\nos.environ[\"MPLBACKEND\"] = \"Agg\"\nimport matplotlib\nmatplotlib.use(\"Agg\")\nimport matplotlib.pyplot as plt\n\n# Data for chart\ncompanies = ['FinEdge Partners', 'TechCorp Inc', 'VertexIQ']\ndeal_values = [200000.00, 199644.00, 197009.00]\n\n# Generate chart\nprint(\"Bar chart showing top 3 deals by value.\")\nfig, ax = plt.subplots()\nax.bar(companies, deal_values, color=['blue', 'green', 'red'])\nax.set_ylabel('Deal Value ($)')\nax.set_title('Top 3 Deals by Value')\nfig.tight_layout()\nchart_path = \"/tmp/chart_output.png\"\nfig.savefig(chart_path, dpi=200, bbox_inches=\"tight\")\nplt.close(fig)\n\n# Signal the host tool where to find the chart (parsed by python_repl_tool)\nprint(f\"CHART_PATH: {chart_path}\")\nprint(\"CHART_NOTES: FinEdge Partners secured the highest deal value.\")\n"
}