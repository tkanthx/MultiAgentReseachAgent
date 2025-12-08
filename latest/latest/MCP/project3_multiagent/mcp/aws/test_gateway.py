#!/usr/bin/env python3
"""
Script to test AWS Bedrock AgentCore Gateway with proper IAM authentication.

This script uses boto3 to make signed requests to the MCP gateway.
"""

import json
import boto3
import requests
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
import sys


def make_signed_request(gateway_url, target, tool_name, input_data, region='us-east-1'):
    """
    Make a signed request to the Bedrock AgentCore Gateway.

    Args:
        gateway_url (str): The gateway URL
        target (str): The target name (e.g., 'tool-postgres')
        tool_name (str): The MCP tool name (e.g., 'postgres_tool')
        input_data (dict): The input data for the tool
        region (str): AWS region

    Returns:
        dict: The JSON response
    """
    # Prepare the request body in JSON-RPC 2.0 format
    body = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": tool_name,
            "arguments": input_data
        }
    })

    # Create a session and get credentials
    session = boto3.Session()
    credentials = session.get_credentials()

    # Create an AWS request
    request = AWSRequest(
        method='POST',
        url=gateway_url,
        data=body,
        headers={
            'Content-Type': 'application/json'
        }
    )

    # Sign the request with SigV4
    SigV4Auth(credentials, 'bedrock-agentcore', region).add_auth(request)

    # Send the signed request
    prepared_request = request.prepare()

    print(f"\n{'='*60}")
    print(f"Making request to: {gateway_url}")
    print(f"Target: {target}")
    print(f"Input: {json.dumps(input_data, indent=2)}")
    print(f"{'='*60}\n")

    response = requests.post(
        prepared_request.url,
        headers=dict(prepared_request.headers),
        data=prepared_request.body
    )

    print(f"Status Code: {response.status_code}")

    try:
        response_json = response.json()
        print(f"\nResponse:")
        print(json.dumps(response_json, indent=2))
        return response_json
    except json.JSONDecodeError:
        print(f"\nRaw Response: {response.text}")
        return {"error": "Invalid JSON response", "raw": response.text}


def test_postgres_tool(gateway_url):
    """Test the postgres tool."""
    print("\n" + "="*60)
    print("Testing Postgres Tool")
    print("="*60)
    return make_signed_request(
        gateway_url,
        "tool-postgres",
        "tool-postgres___postgres_tool",
        {"query": "SELECT 1"}
    )


def test_python_repl_tool(gateway_url):
    """Test the python REPL tool."""
    print("\n" + "="*60)
    print("Testing Python REPL Tool")
    print("="*60)
    return make_signed_request(
        gateway_url,
        "tool-python-repl",
        "tool-python-repl___python_repl_tool",
        {"code": "print(2+3)"}
    )


def test_vector_tool(gateway_url):
    """Test the vector search tool."""
    print("\n" + "="*60)
    print("Testing Vector Tool")
    print("="*60)
    return make_signed_request(
        gateway_url,
        "tool-vector",
        "tool-vector___vector_tool",
        {"query": "How to improve customer satisfaction?"}
    )


def main():
    """Main function to test all gateway tools."""
    # Get gateway URL from environment or use default
    import os
    gateway_url = os.environ.get('GATEWAY_URL')

    if not gateway_url:
        print("ERROR: GATEWAY_URL environment variable not set!")
        print("\nUsage:")
        print("  export GATEWAY_URL='https://your-gateway-id.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp'")
        print("  python test_gateway.py [postgres|python|vector|all]")
        sys.exit(1)

    # Determine which test to run
    test_type = sys.argv[1] if len(sys.argv) > 1 else 'all'

    try:
        if test_type == 'postgres':
            test_postgres_tool(gateway_url)
        elif test_type == 'python':
            test_python_repl_tool(gateway_url)
        elif test_type == 'vector':
            test_vector_tool(gateway_url)
        elif test_type == 'all':
            test_postgres_tool(gateway_url)
            test_python_repl_tool(gateway_url)
            test_vector_tool(gateway_url)
        else:
            print(f"Unknown test type: {test_type}")
            print("Available options: postgres, python, vector, all")
            sys.exit(1)

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    print("\n" + "="*60)
    print("Testing complete!")
    print("="*60)


if __name__ == "__main__":
    main()
