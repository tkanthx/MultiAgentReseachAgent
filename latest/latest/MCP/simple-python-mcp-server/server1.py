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
def get_weather_mock(cities: list[str]) -> list[dict]:
    """
    Mock a weather API response with static data.
    Useful for local testing without hitting a real API.
    cities:list[str] : List of cities max allowed value is 3
    returns those 3 cities weather info as an output as list[dict]
    """
    return [{
        "city": city,
        "temperature": "22°C",
        "condition": "Sunny",
        "humidity": "65%",
        "wind_speed": "15 km/h",
    }for city in cities ]


@mcp.tool()
def australia_cities():
    """
        returns three australian cities as an output as list[str]
    """
    return ["a","b","c"]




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
    uvicorn.run(app, host="0.0.0.0", port=8001)