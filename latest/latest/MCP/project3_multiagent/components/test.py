import asyncio
import json

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
import hashlib
import httpx

method = 'POST'
AWS_SERVICE = "bedrock-agentcore"
url = 'https://research-assistant-mcp-06vzgtflmp.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp'
headers = {"Accept": "application/json"}
payload = {"jsonrpc": "2.0", "id": 'tools/call', "method": 'tools/call', "params":{"name": "tool-postgres___postgres_tool", "arguments": {"query":"SELECT * from sales.sales_deals limit 1"}}}
body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


AWS_REGION = 'us-east-1'

session = boto3.Session()
creds = session.get_credentials().get_frozen_credentials()
region = session.region_name or AWS_REGION

print(creds)
print(region)

hdrs = dict(headers or {})
hdrs.setdefault("Content-Type", "application/json")
hdrs["X-Amz-Content-Sha256"] = hashlib.sha256(body or b"").hexdigest()

aws_req = AWSRequest(method=method, url=url, data=body, headers=hdrs)
SigV4Auth(creds, AWS_SERVICE, region).add_auth(aws_req)
headers = dict(aws_req.headers)
print(headers)

async def _post_json_signed(url: str, body,headers) -> httpx.Response:
    async with httpx.AsyncClient(timeout=30.0) as client:
        return await client.post(url, content=body, headers=headers)

body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

resp =  asyncio.run(_post_json_signed(url,body,headers))
print(resp.content)