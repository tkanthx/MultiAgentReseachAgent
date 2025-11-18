# mcp_client.py
# This module defines the GatewayMCPClient class for interacting with
# the MCP Gateway via JSON-RPC. It handles tool listing, prompt retrieval,
# and tool calls using signed requests.

import json
from typing import Any, Dict, List, Optional

from MCP.project3_multiagent.components.prompts import get_prompt
from MCP.project3_multiagent.components.sigv4 import _post_json_signed
# Import signed post function
 # Import local prompt getter


class GatewayMCPClient:
    """
    Client for interacting with the MCP Gateway using JSON-RPC.
    """

    def __init__(self, url: str):
        """
        Initialize the client with the gateway URL.

        Args:
            url (str): The URL of the MCP Gateway.
        """
        self.url = url

    async def _rpc(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Make a JSON-RPC call to the gateway.

        Args:
            method (str): RPC method name.
            params (Optional[Dict[str, Any]]): Parameters for the method.

        Returns:
            Dict[str, Any]: The 'result' from the response.

        Raises:
            RuntimeError: If the response indicates an error.
        """
        req = {"jsonrpc": "2.0", "id": method, "method": method}
        if params:
            req["params"] = params
        resp = await _post_json_signed(self.url, req)
        if resp.status_code != 200:
            raise RuntimeError(f"MCP HTTP {resp.status_code}: {resp.text}")
        data = resp.json()
        if "error" in data:
            raise RuntimeError(f"MCP {method} error: {data['error']}")
        return data.get("result", {})

    async def list_tools(self) -> List[Dict[str, Any]]:
        """
        List available tools from the gateway.

        Returns:
            List[Dict[str, Any]]: List of tool dictionaries.
        """
        res = await self._rpc("tools/list")
        return res.get("tools", [])

    async def get_prompt(self, name: str, server: str = "main") -> List[Dict[str, Any]]:
        """
        Get a prompt by name. Currently uses local prompts; can be extended to fetch from server.

        Args:
            name (str): Prompt name.
            server (str): Server identifier (default: "main").

        Returns:
            List[Dict[str, Any]]: List of message dictionaries.
        """
        # For now, use local get_prompt; later, uncomment to fetch from gateway
        # res = await self._rpc("prompts/get", {"name": name, "server": server})
        # return res.get("messages", [])
        return [{"role": "system", "content": get_prompt(name)}]

    async def call_tool(self, full_tool_name: str, arguments: Dict[str, Any]) -> Any:
        """
        Call a tool by name with arguments.

        Args:
            full_tool_name (str): Full name of the tool.
            arguments (Dict[str, Any]): Tool arguments.

        Returns:
            Any: The tool's result, flattened if necessary.
        """
        res = await self._rpc("tools/call", {"name": full_tool_name, "arguments": arguments})
        # Flatten content if it's a list of text blocks
        content = res.get("content", [])
        if isinstance(content, list):
            return "\n".join([c.get("text", str(c)) for c in content])
        return str(content)