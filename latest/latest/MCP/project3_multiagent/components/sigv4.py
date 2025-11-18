# sigv4.py
# This module provides functions for generating SigV4 signed headers
# and making signed POST requests to AWS services. It ensures secure
# authentication for API calls.

import hashlib
import json
from typing import Any, Dict
from urllib.parse import urlparse

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
import httpx

from MCP.project3_multiagent.configs.agent import AWS_REGION, AWS_BEDROCK_SERVICE_NAME, GATEWAY_URL  # Import from config

GATEWAY_HOST = (urlparse(GATEWAY_URL).hostname or "").lower()

def _sigv4_headers(method: str, url: str, headers: Dict[str, str], body: bytes) -> Dict[str, str]:
    """
    Generate SigV4 signed headers for an AWS request.

    Args:
        method (str): HTTP method (e.g., "POST").
        url (str): The URL of the request.
        headers (Dict[str, str]): Initial headers.
        body (bytes): Request body as bytes.

    Returns:
        Dict[str, str]: Signed headers.
    """
    # Create a new Boto3 session to access AWS credentials
    session = boto3.Session()

    # Get frozen credentials to ensure they don't change during the signing process
    creds = session.get_credentials().get_frozen_credentials()

    # Determine the AWS region, falling back to AWS_REGION if not set in the session
    region = session.region_name or AWS_REGION

    # Create a copy of the provided headers or an empty dict if none provided
    hdrs = dict(headers or {})

    # Set default Content-Type to application/json if not already set
    hdrs.setdefault("Content-Type", "application/json")

    # Compute the SHA256 hash of the body (or empty bytes if body is None) and add it as a header
    hdrs["X-Amz-Content-Sha256"] = hashlib.sha256(body or b"").hexdigest()

    # Create an AWSRequest object with the method, URL, body, and headers
    aws_req = AWSRequest(method=method, url=url, data=body, headers=hdrs)

    # Initialize SigV4Auth with credentials, service name, and region, then add authentication to the request
    SigV4Auth(creds, AWS_BEDROCK_SERVICE_NAME, region).add_auth(aws_req)

    # Return the signed headers as a dictionary
    return dict(aws_req.headers)


async def _post_json_signed(url: str, payload: Dict[str, Any]) -> httpx.Response:
    """
    Make a signed POST request with JSON payload.

    Args:
        url (str): The URL to post to.
        payload (Dict[str, Any]): JSON-serializable payload.

    Returns:
        httpx.Response: The response object.

    Raises:
        RuntimeError: If the request fails.
    """
    # Serialize the payload to JSON, ensuring ASCII is not forced and using compact separators
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    # Generate signed headers for a POST request, including Accept header for JSON response
    headers = _sigv4_headers("POST", url, {"Accept": "application/json"}, body)

    # Create an asynchronous HTTP client with a 30-second timeout
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Send the POST request with the signed headers and body, then return the response
        return await client.post(url, content=body, headers=headers)