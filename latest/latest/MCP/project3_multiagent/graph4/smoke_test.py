
import asyncio

from MCP.project3_multiagent.components.mcp_client import GatewayMCPClient
from MCP.project3_multiagent.configs.agent import GATEWAY_URL


async def test():
    gw = GatewayMCPClient(GATEWAY_URL)
    print(await gw.list_tools())  # should show your 3 tools
    res = await gw.call_tool("tool-postgres___postgres_tool", {"query":"SELECT 1"})
    print(res)
asyncio.run(test())