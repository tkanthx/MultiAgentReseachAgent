import asyncio
import os
import logging
from typing import Any, Dict, List

from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools  # optional, for introspection
from langchain_mcp_adapters.prompts import load_mcp_prompt
from langchain_mcp_adapters.resources import load_mcp_resources

from langgraph.prebuilt import create_react_agent

# ------------- Configuration & Logging -------------

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

# You may want to override to DEBUG for more verbosity
# logger.setLevel(logging.DEBUG)


async def build_agent_from_mcp(mcp_servers: Dict[str, Any], prompt_name: str = "system_prompt"):
    """
    Build a LangGraph ReAct agent connected to one or more MCP servers.
    - mcp_servers: mapping server_name → {transport, url or command, etc.}
    - prompt_name: which MCP prompt to fetch for system instructions
    """
    # Initialize the multi-server MCP client
    client = MultiServerMCPClient(mcp_servers)
    logger.info("Initialized MultiServerMCPClient with servers: %s", list(mcp_servers.keys()))
    # Optionally, fetch tools to see what's available
    try:
        tools = await client.get_tools()
        print(tools)
        logger.info("Loaded MCP tools: %s", [t.name for t in tools])
    except Exception as e:
        logger.error("Error loading tools from MCP: %s", e)
        raise

    # Optionally, fetch resources (if your MCP servers expose them)
    # try:
    #     resources = await client.get_resources(server_name="weather-sydney")
    #     logger.info("Loaded MCP resources (treated as tools): %s", [r.name for r in resources])
    # except Exception as e:
    #     logger.warning("Could not load resources from MCP: %s", e)
    #     resources = []

    # Fetch the system prompt (if defined) from one of the MCP servers
    system_prompt_text = ""
    try:
        prompt_msgs = await client.get_prompt("weather-sydney",prompt_name=prompt_name)
        # prompt_msgs is likely a list of PromptMessage-like objects
        # Each has a .content attribute (string)
        system_prompt_text = "\n".join(pm.content for pm in prompt_msgs)
        logger.info("Loaded system prompt from MCP '%s': %s", prompt_name, system_prompt_text)
    except Exception as e:
        logger.warning("Could not load prompt '%s' from MCP: %s", prompt_name, e)
        # Leave system_prompt_text empty or fallback default

    # Build the agent with create_react_agent
    llm = ChatOpenAI()  # defaults: use your environment API keys etc.

    # Combine tools + resources as agent tool list
    agent_tools = tools

    # If you want to prepend the system prompt into the agent's prompt template, you can:
    # Some versions of create_react_agent accept a `prompt` parameter
    # but if not, you can embed it via a "system" message in initial messages.
    # For now, we start with a "system" prompt injection manually:
    # We'll inject it as the first human message (or internal message) later.

    agent = create_react_agent(llm, agent_tools)

    logger.info("ReAct agent created")

    return client, agent


async def interactive_query(client: MultiServerMCPClient, agent, user_query: str):
    """
    Run a query through the agent, capturing logs, errors, and returning the output string.
    """
    try:
        # Prepare messages payload. We can inject system prompt as a preliminary message, if available:
        messages = [HumanMessage(content=user_query)]
        # Some create_react_agent accept a `messages` entry directly in invocation
        invoke_input = {"messages": messages}

        logger.info("Invoking agent with user query: %s", user_query)
        result: Dict[str, Any] = await agent.ainvoke(invoke_input)
        logger.info("Agent invocation complete: %s", result)

        # The result is usually a dict containing "messages" with a list of chat messages
        if "messages" in result and isinstance(result["messages"], list):
            last_msg = result["messages"][-1]
            content = getattr(last_msg, "content", None)
            return content
        else:
            logger.warning("Unexpected agent result format: %s", result)
            # fallback: convert entire result to string
            return str(result)
    except Exception as e:
        logger.exception("Error during agent invocation")
        return f"Error: {str(e)}"


async def main():
    # Define your MCP server configurations
    # E.g. matching your working example:
    mcp_servers = {
        "generic": {
            "transport": "streamable_http",
            "url": "http://localhost:8000/mcp",
        },
        "custom_tourist_": {
            "transport": "streamable_http",
            # "url": "https://mcp.tavily.com/mcp/?tavilyApiKey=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",
            "url": "https://mcp.tavily.com/mcp/?tavilyApiKey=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",
        }
        # You can add more servers here
    }
    mcp_servers = {
        "generic": {
            "transport": "streamable_http",
            "url": "http://localhost:8001/mcp",
        },
        "tavily": {
            "transport": "streamable_http",
            # "url": "https://mcp.tavily.com/mcp/?tavilyApiKey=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",
            "url": "https://mcp.tavily.com/mcp/?tavilyApiKey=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",
        }
        # You can add more servers here
    }

    client, agent = await build_agent_from_mcp(mcp_servers, prompt_name="system_prompt")

    # Example user query
    # user_query = (
    #     "Hi, I want to fly to some city in Australia today, "
    #     "but it needs to be sunny. Get me ticket prices for all sunny cities you can find."
    # )
    user_query = (
        "multiple 10 with 100,"
        "then add 5."
    )

    response = await interactive_query(client, agent, user_query)
    print("Agent final response:", response)


if __name__ == "__main__":
    asyncio.run(main())