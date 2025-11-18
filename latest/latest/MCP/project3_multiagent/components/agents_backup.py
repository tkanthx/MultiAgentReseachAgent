import asyncio
import json
import logging
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.prebuilt import create_react_agent
from langchain_mcp_adapters.prompts import load_mcp_prompt
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain_mcp_adapters.resources import load_mcp_resources

from project1_singleagent.serve import logger

load_dotenv()

# Global LLM instance for all ReAct agents, using GPT-4o for reasoning and tool use
logger.debug("Initializing global LLM instance with GPT-4o")
llm = ChatOpenAI(model="gpt-4o")
logger.info("Global LLM instance initialized successfully")

# Global agents
# Web Search Agent: This agent is responsible for performing web searches using the 'tavily_search' tool to gather factual information from the internet. It is constrained to only use the search tool and finalize output without further actions.
web_search_agent = None
# Chart Agent: This agent executes Python code via a REPL to generate and save charts based on provided data. It outputs specific metadata for downstream processing, ensuring charts are created in a headless environment suitable for server-side execution.
chart_agent = None
# Chart Summary Agent: This agent generates concise textual summaries (captions) for generated charts. It has no tools and focuses solely on producing descriptive output without directly referencing the chart file.
chart_summary_agent = None
# Internal Data Agent: This agent queries internal company data from Postgres (structured sales deals) and a vector database (semantic search over meeting notes). It selects appropriate tools based on whether the query is structured/numeric or qualitative/thematic.
internal_data_agent = None

# Define MCP server configuration
mcp_servers = {
    "main": {
        "transport": "streamable_http",
        "url": "https://research-assistant-mcp-qpbc6fwjmn.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp",
    }
}

# Initialize the multi-server MCP client
client = MultiServerMCPClient(mcp_servers)
logger.info("Initialized MultiServerMCPClient with servers: %s", list(mcp_servers.keys()))

async def build_agent_from_mcp(
    client: MultiServerMCPClient,
    prompt_name: str,
    tool_names: Optional[List[str]] = None
):
    """
    Build a LangGraph ReAct agent using tools and prompt from MCP.
    - client: The MCP client instance
    - prompt_name: Name of the prompt to fetch from MCP
    - tool_names: Optional list of tool names to filter and use
    """
    # Fetch tools from MCP
    try:
        tools = await client.get_tools()
        logger.info("Loaded MCP tools: %s", [t.name for t in tools])
    except Exception as e:
        logger.error("Error loading tools from MCP: %s", e)
        raise

    # Filter tools if tool_names provided
    if tool_names:
        tools = [t for t in tools if t.name in tool_names]
        logger.info("Filtered tools to: %s", [t.name for t in tools])

    # Fetch the system prompt from MCP
    system_prompt_text = ""
    try:
        prompt_msgs = await client.get_prompt("main",prompt_name=prompt_name)
        #prompt_msgs = await load_mcp_prompt(client, prompt_name)
        prompts = [json.loads(pm.content) for pm in prompt_msgs]
        system_prompt_text = "\n".join(prompt["content"]["text"] for prompt in prompts)  # Assuming TextContent
        logger.info("Loaded prompt '%s' from MCP: %s", prompt_name, system_prompt_text[:100] + "...")
    except Exception as e:
        logger.error("Could not load prompt '%s' from MCP: %s", prompt_name, e)
        raise

    # Combine tools and resources
    agent_tools = tools

    # Create the ReAct agent with the system prompt as messages_modifier
    agent = create_react_agent(
        llm,
        tools = agent_tools,
        prompt = system_prompt_text
    )

    logger.info("ReAct agent created for prompt: %s", prompt_name)

    return agent

# Build each agent
logger.debug("Building web_search_agent")
web_search_agent = asyncio.run(build_agent_from_mcp(
    client,
    prompt_name="web_search_prompt",
    tool_names=["tavily_search"]
))
logger.info("Web search agent created successfully")

logger.debug("Building chart_agent")
chart_agent = asyncio.run(build_agent_from_mcp(
    client,
    prompt_name="chart_prompt",
    tool_names=["python_repl_tool"]
))
logger.info("Chart agent created successfully")
logger.debug("Building chart_summary_agent")

chart_summary_agent = asyncio.run(build_agent_from_mcp(
    client,
    prompt_name="chart_summary_prompt",
    tool_names=[]
))
logger.info("Chart summary agent created successfully")
logger.debug("Building internal_data_agent")

internal_data_agent = asyncio.run(build_agent_from_mcp(
    client,
    prompt_name="data_researcher_prompt",
    tool_names=["postgres_tool", "vector_tool"]
))
logger.info("Data Research agent created successfully")