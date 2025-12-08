#!/usr/bin/env python3
"""
Simple test to list tools from the MCP gateway.
"""

import json
import boto3
import requests
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
import os


def make_signed_request(gateway_url, body_dict, region='us-east-1'):
    """Make a signed request to the gateway."""
    body = json.dumps(body_dict)

    session = boto3.Session()
    credentials = session.get_credentials()

    request = AWSRequest(
        method='POST',
        url=gateway_url,
        data=body,
        headers={'Content-Type': 'application/json'}
    )

    SigV4Auth(credentials, 'bedrock-agentcore', region).add_auth(request)
    prepared_request = request.prepare()

    response = requests.post(
        prepared_request.url,
        headers=dict(prepared_request.headers),
        data=prepared_request.body
    )

    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    return response.json()


# Get gateway URL
gateway_url = os.environ.get('GATEWAY_URL')

if not gateway_url:
    print("ERROR: GATEWAY_URL not set")
    exit(1)

print(f"Gateway URL: {gateway_url}\n")

# Test 1: List tools
print("=" * 60)
print("Test 1: List available tools")
print("=" * 60)
make_signed_request(gateway_url, {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/list"
})

print("\n" + "=" * 60)
print("Test 2: Call postgres tool")
print("=" * 60)
make_signed_request(gateway_url, {
    "jsonrpc": "2.0",
    "id": 2,
    "method": "tools/call",
    "params": {
        "name": "postgres_tool",
        "arguments": {"query": "SELECT 1"}
    }
})
