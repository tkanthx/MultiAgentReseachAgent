"""
FastMCP Server with Tools, Resources, and Prompts
-------------------------------------------------

This server demonstrates a complete example using the Model Context Protocol (MCP)
implemented via the FastMCP framework (a Starlette-based HTTP/ASGI app).

It exposes three kinds of capabilities:
  1 Tools     – Functions the client can call remotely
  2 Resources – Named content endpoints that act like "URIs"
  3 Prompts   – Structured message templates for LLM prompt engineering

You can start this server with:
    python server.py

and connect with the Python MCP client via:
    streamablehttp_client("http://localhost:8000/mcp")
"""
import mcp.types
import requests
from typing import List
import mcp.types as types
from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse

# ============================================================================
# SERVER INITIALIZATION
# ============================================================================
# FastMCP is a Starlette-compatible ASGI app builder for MCP servers.
# It automatically handles:
#   - Protocol negotiation and message routing
#   - Tool, resource, and prompt registration via decorators
#   - Async HTTP transport integration (streamable HTTP)
mcp = FastMCP("my-mcp-server")


# ============================================================================
# TOOLS SECTION
# ============================================================================
# Tools are callable functions exposed to MCP clients.
# Each function registered via @mcp.tool() becomes available to `session.call_tool()` calls.

@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two integers and return the sum."""
    return a + b


@mcp.tool()
def multiply(a: int, b: int) -> int:
    """Multiply two integers and return the product."""
    return a * b


@mcp.tool()
def get_user(user_id: int) -> dict:
    """
    Fetch user data from a public JSONPlaceholder API.
    This demonstrates an example of an MCP tool integrating with an external HTTP service.
    """
    try:
        resp = requests.get(f"https://jsonplaceholder.typicode.com/users/{user_id}")
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as e:
        raise ValueError(f"Failed to fetch user {user_id}: {e}")


@mcp.tool()
def calculate_factorial(n: int) -> int:
    """
    Compute factorial iteratively for demonstration of local computation tools.
    Includes validation for non-negative integers.
    """
    if n < 0:
        raise ValueError("Factorial is not defined for negative numbers")
    if n in (0, 1):
        return 1
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result


# ============================================================================
# RESOURCES SECTION
# ============================================================================
# Resources provide *read-only URIs* (like mini endpoints) that clients can query via
# `session.read_resource("schema://...")`.

@mcp.resource("greeting://{name}")
def get_greeting(name: str) -> str:
    """Generate a personalized greeting for a user."""
    return f"Hello, {name}! Welcome to our MCP server."


@mcp.resource("config://server")
def get_server_config() -> str:
    """Return mock server configuration information for testing."""
    return """
Server Configuration:
- Name: my-mcp-server
- Version: 1.0.0
- Environment: Production
- Max Connections: 100
- Timeout: 30s
"""


@mcp.resource("docs://{topic}")
def get_documentation(topic: str) -> str:
    """
    Provide basic documentation for tools, resources, and prompts.
    Demonstrates resource mapping with dynamic path parameters.
    """
    docs = {
        "api": "API Documentation: Use REST endpoints at /api/v1/...",
        "auth": "Authentication: Use Bearer tokens in Authorization header.",
        "tools": "Available tools: add, multiply, get_user, get_weather_mock, calculate_factorial.",
        "resources": "Available resources: greeting, config, docs, stats.",
        "prompts": "Available prompts: review_code, debug_help, api_integration, refactor_suggestion.",
    }
    return docs.get(topic.lower(), f"No documentation available for: {topic}")


@mcp.resource("stats://usage")
def get_usage_stats() -> str:
    """Return mock usage metrics for demonstration purposes."""
    return """
Usage Statistics:
- Total Requests: 1,234
- Active Users: 56
- Uptime: 99.9%
- Avg Response Time: 45ms
"""


# ============================================================================
# PROMPTS SECTION
# ============================================================================
# Prompts define reusable prompt templates for LLM tasks.
# Each prompt returns a list of PromptMessage objects that define a message sequence.
# Clients can call `session.get_prompt("name", {"param": value})`.

@mcp.prompt()
def review_code(code: str) -> List[types.PromptMessage]:
    """Prompt template for reviewing source code."""
    return [
        types.PromptMessage(
            role="user",
            content=types.TextContent(type="text", text="Please review this code for bugs, style, and improvements:")
        ),
        types.PromptMessage(role="user", content=types.TextContent(type="text", text=code)),
        types.PromptMessage(
            role="assistant",
            content=types.TextContent(type="text", text="Start your review with a summary, then list issues bullet-point style.")
        ),
    ]



@mcp.prompt()
def debug_help(error_message: str, context: str = "") -> List[types.PromptMessage]:
    """Prompt template for debugging assistance with optional contextual details."""
    messages = [
        types.PromptMessage(
            role="user",
            content=types.TextContent(type="text", text=f"I'm encountering the following error:\n\n{error_message}")
        )
    ]

    if context:
        messages.append(
            types.PromptMessage(
                role="user",
                content=types.TextContent(type="text", text=f"Context: {context}")
            )
        )

    messages.append(
        types.PromptMessage(
            role="assistant",
            content=types.TextContent(type="text", text="Let me help you debug this. I'll analyze the error and suggest solutions.")
        )
    )
    return messages


@mcp.prompt()
def api_integration(service_name: str, endpoint: str) -> List[types.PromptMessage]:
    """Prompt template for generating integration instructions for an API."""
    return [
        types.PromptMessage(
            role="user",
            content=types.TextContent(
                type="text",
                text=f"I need to integrate with {service_name} API using endpoint: {endpoint}"
            )
        ),
        types.PromptMessage(
            role="assistant",
            content=types.TextContent(
                type="text",
                text="I'll help you integrate this API. Please provide: authentication method, request format, and expected response."
            )
        ),
    ]


@mcp.prompt()
def refactor_suggestion(code: str, goal: str) -> List[types.PromptMessage]:
    """Prompt template for providing code refactoring suggestions."""
    return [
        types.PromptMessage(
            role="user",
            content=types.TextContent(type="text", text=f"I want to refactor this code with the goal: {goal}\n\nCode:\n{code}")
        ),
        types.PromptMessage(
            role="assistant",
            content=types.TextContent(
                type="text",
                text="I'll suggest refactoring improvements focusing on your goal and explain each change."
            )
        ),
    ]

@mcp.prompt()
def system_prompt() -> List[types.PromptMessage]:
    return [
        types.PromptMessage(
            role="user",
            content=types.TextContent(type="text",
                                       text="You are an expert code reviewer. Be critical, thorough, and constructive.")
        )
    ]

# ============================================================================
# 🩺 CUSTOM ROUTE SECTION
# ============================================================================
# You can register custom HTTP routes (beyond MCP protocol routes)
# for operational monitoring, health checks, or metrics endpoints.
@mcp.custom_route("/health", methods=["GET"])
async def health_check(request: Request) -> JSONResponse:
    """Simple JSON-based health check for load balancers or Kubernetes probes."""
    return JSONResponse({"status": "healthy", "service": "mcp-server"})


# ============================================================================
# ENTRY POINT
# ============================================================================
if __name__ == "__main__":
    # Create ASGI app for deployment under Uvicorn, Hypercorn, etc.
    # `streamable_http_app()` exposes an ASGI app that supports the Streamable HTTP transport
    # compatible with MCP clients.
    app = mcp.streamable_http_app()

    # Launch the server via Uvicorn (default host: 0.0.0.0 allows external connections)
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)