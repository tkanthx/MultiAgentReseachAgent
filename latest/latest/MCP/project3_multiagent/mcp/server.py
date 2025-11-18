# server.py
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

from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse

import tools
import prompts

# ============================================================================
# SERVER INITIALIZATION
# ============================================================================
mcp = FastMCP("my-mcp-server")

# Register tools and prompts
tools.register(mcp)
prompts.register(mcp)

# ============================================================================
# 🩺 CUSTOM ROUTE SECTION
# ============================================================================
@mcp.custom_route("/health", methods=["GET"])
async def health_check(request: Request) -> JSONResponse:
    """Simple JSON-based health check for load balancers or Kubernetes probes."""
    return JSONResponse({"status": "healthy", "service": "mcp-server"})

# ============================================================================
# ENTRY POINT
# ============================================================================
if __name__ == "__main__":
    # Create ASGI app for deployment under Uvicorn, Hypercorn, etc.
    app = mcp.streamable_http_app()

    # Launch the server via Uvicorn with configurable host and port
    import argparse
    import uvicorn

    parser = argparse.ArgumentParser(description="Run the MCP server.")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind the server to")
    parser.add_argument("--port", type=int, default=8001, help="Port to run the server on")
    args = parser.parse_args()

    uvicorn.run(app, host=args.host, port=args.port)