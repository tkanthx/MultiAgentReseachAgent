import boto3, json
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
import requests

url = "https://research-assistant-mcp-qpbc6fwjmn.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp"
region = "us-east-1"
service = "bedrock-agentcore"

session = boto3.Session()
creds = session.get_credentials().get_frozen_credentials()

payload = {
  "jsonrpc": "2.0",
  "id": "test",
  "method": "tools/list"
}

req = AWSRequest(method="POST", url=url, data=json.dumps(payload), headers={"Content-Type": "application/json"})
SigV4Auth(creds, service, region).add_auth(req)

resp = requests.post(url, data=req.body, headers=dict(req.headers))
print(resp.status_code, resp.text)