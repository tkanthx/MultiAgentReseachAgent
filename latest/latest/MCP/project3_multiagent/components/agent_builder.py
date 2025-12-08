# agent_builder.py
# This module builds ReAct agents using LangChain and integrates
# with the MCP Gateway for tools and prompts.

import asyncio
from typing import List, Optional

from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent

from MCP.project3_multiagent.components.mcp_client import GatewayMCPClient
from MCP.project3_multiagent.components.prompts import get_prompt
from MCP.project3_multiagent.components.tools_builder import _normalize, build_lc_tools
from MCP.project3_multiagent.configs.agent import GATEWAY_URL  # Import config and logger

 # Import tool builder
from MCP.project3_multiagent.utils.logger import logger

# Initialize LLM (shared across agents)
# Note: Rate limiting is applied at the orchestration layer (nodes.py)
# to avoid compatibility issues with LangGraph's create_react_agent
llm = ChatOpenAI(
    model="gpt-4o",
    max_retries=3,  # Built-in OpenAI retry
    request_timeout=60,
)
logger.info("Agent builder LLM initialized")


async def build_agent_from_gateway(
        gateway_url: str,
        prompt_name: str,
        include_tools: Optional[List[str]] = None,
):
    """
    Build a ReAct agent from the MCP Gateway.

    Args:
        gateway_url (str): URL of the gateway.
        prompt_name (str): Name of the prompt to use.
        include_tools (Optional[List[str]]): List of tool names to include (normalized).

    Returns:
        Agent: The created ReAct agent.
    """
    gw = GatewayMCPClient(gateway_url)

    # Fetch and log all tools
    all_tools = await gw.list_tools()
    logger.debug("Gateway tools: %s", [t["name"] for t in all_tools])

    # Filter tools if specified
    if include_tools:
        want = set(include_tools)
        all_tools = [t for t in all_tools if _normalize(t["name"]) in want]
        logger.debug("Filtered tools: %s", [t["name"] for t in all_tools])

    # Build LangChain tools
    lc_tools = build_lc_tools(all_tools, gw)

    # Fetch prompt messages
    system_prompt = get_prompt(prompt_name)
    # prompt_text_parts = []
    # for m in msgs:
    #     c = m.get("content")
    #     if isinstance(c, str):
    #         prompt_text_parts.append(c)
    #     elif isinstance(c, dict) and "text" in c:
    #         prompt_text_parts.append(c["text"])
    # system_prompt = "\n".join(prompt_text_parts)

    # Create the ReAct agent
    agent = create_react_agent(llm, tools=lc_tools, prompt=system_prompt)
    return agent


def build_sync_agent(prompt_name: str, include_tools: Optional[List[str]] = None):
    """
    Synchronous wrapper for building an agent.

    Args:
        prompt_name (str): Prompt name.
        include_tools (Optional[List[str]]): Tools to include.

    Returns:
        Agent: The created agent.
    """
    return asyncio.run(build_agent_from_gateway(GATEWAY_URL, prompt_name, include_tools))