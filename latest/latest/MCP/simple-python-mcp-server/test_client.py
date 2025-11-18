"""
test_client.py
---------------
This script tests interaction with a running MCP (Model Context Protocol) server over
the Streamable HTTP transport.

It verifies three capabilities of the server:
1. Calling a registered tool (add)
2. Reading a resource (greeting://{name})
3. Fetching a parameterized prompt (review_code)

The client connects to the MCP server at http://localhost:8000/mcp using
the asynchronous streamable HTTP interface.
"""

import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
import logging

logging.getLogger("httpx").setLevel(logging.DEBUG)
logging.getLogger("httpcore").setLevel(logging.DEBUG)

async def test_server():
    """
    Main asynchronous test routine that:
    - Opens a bidirectional stream to the MCP server
    - Initializes a ClientSession
    - Calls a tool
    - Reads a resource
    - Fetches a prompt template
    """

    # Establish a duplex (bi-directional) connection to the MCP server.
    # `streamablehttp_client` returns a tuple:
    # (read_stream, write_stream, transport_metadata)
    #   - read_stream  -> async reader for incoming events
    #   - write_stream -> async writer for outgoing messages
    #   - _            -> unused transport metadata (e.g. connection info)
    async with streamablehttp_client("http://44.211.217.114:8080/mcp") as (read_stream, write_stream, _):

        # Create a high-level ClientSession over the transport streams.
        # This abstracts away message passing, protocol negotiation, and serialization.
        """
        	•	write_stream is used by your client to send requests (tool calls, prompt requests, resource reads) to the server.
	        •	read_stream is used to receive responses, server-initiated messages, or streaming updates from the server.
        """
        async with ClientSession(read_stream, write_stream) as session:

            # Initialize the session by performing MCP handshake and capability exchange.
            await session.initialize()

            # -------------------------------------------------------------------------
            # TOOL TEST
            # -------------------------------------------------------------------------
            # Invokes the "add" tool registered on the MCP server with two input arguments.
            # Expected behavior: server should add 5 + 7 = 12 and return a response object.
            tools = await session.list_tools()
            print(tools)
            # result = await session.call_tool("add", {"a": 5, "b": 7})
            #
            # # The server’s response content is typically a list of structured output parts.
            # # Here, we assume the first content block contains the textual result.
            # print(f"Add result: {result.content[0].text}")
            #
            # # -------------------------------------------------------------------------
            # # RESOURCE TEST
            # # -------------------------------------------------------------------------
            # # Requests a resource with the URI schema "greeting://Bob".
            # # The server’s resource registry should have a corresponding handler
            # # that generates a personalized greeting string.
            # greeting = await session.read_resource("greeting://Bob")
            #
            # # `contents` holds one or more resource payloads (e.g. text, JSON, file).
            # print(f"Greeting: {greeting.contents[0].text}")
            #
            # # -------------------------------------------------------------------------
            # # PROMPT TEST
            # # -------------------------------------------------------------------------
            # # Fetches a named prompt template from the MCP server called "review_code".
            # # This demonstrates parameterized retrieval where the prompt template can
            # # be populated dynamically with input variables (here: `code`).
            # prompt_result = await session.get_prompt("review_code", {"code": "def x(): pass"})
            #
            # # The prompt response contains a list of structured messages (system, user, assistant)
            # print(f"Prompt messages: {len(prompt_result.messages)}")
            #
            # # Iterate through messages in the prompt template
            # for msg in prompt_result.messages:
            #     # Each message has a role (system/user/assistant) and a text content body.
            #     print(f"{msg.role}: {msg.content.text}")

    # Once all async context managers exit, the underlying HTTP stream is closed automatically.


# Entry point for running the async test
if __name__ == "__main__":
    # asyncio.run ensures proper event loop lifecycle management.
    asyncio.run(test_server())