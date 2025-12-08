# graph3_main.py
import asyncio
import logging
import sys
from pathlib import Path
from langchain_core.messages import HumanMessage

# Add parent directories to path for imports
# This adds .../latest/latest/ to the path so imports like "from MCP.project3_multiagent..." work
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from graph import build_graph
from project1_singleagent.serve import logger

# Compiles the workflow graph once at module load
logger.info("Building and compiling the workflow graph")
graph = build_graph()


async def run_query(query: str,
              enabled_agents: list = ["web_researcher", "data_researcher", "chart_generator", "chart_summarizer", "synthesizer"]) -> str:
    """
    Runs a user query through the multi-agent workflow and returns the final answer.

    This high-level function initializes the state with the query and enabled agents,
    invokes the graph, and extracts the final_answer from the result.

    Args:
        query (str): The user's input query to process.
        enabled_agents (list, optional): List of agent names to enable. Defaults to all core agents.

    Returns:
        str: The synthesized final answer from the workflow.
    """
    logger.debug(f"Starting run_query with query: '{query}' and enabled_agents: {enabled_agents}")
    state = {
        "messages": [HumanMessage(content=query)],
        "user_query": query,
        "enabled_agents": enabled_agents,
    }
    logger.debug("Invoking graph with initialized state")
    
    # Configure recursion limit to prevent infinite loops
    config = {"recursion_limit": 50}
    
    result = await graph.ainvoke(state, config=config)
    final_answer = result["final_answer"]
    logger.debug(f"Graph invocation completed. Final answer length: {len(final_answer)} characters")
    logger.info(f"Processed query: '{query}'")
    return final_answer


# Example usage and entry point for the script
if __name__ == "__main__":
    # query1 = "Chart the current market capitalization of the top 5 banks in the US?"
    # logger.info(f"Running example query 1: {query1}")
    # result1 = asyncio.run(run_query(query1))
    # print(result1)

    query2 = "What are our top 3 customer deals? Chart the deal value for each."
    logger.info(f"Running example query 2: {query2}")
    result2 = asyncio.run(run_query(query2))
    print(result2)

    query3 = "Identify our pending deals, research if they may be experiencing regulatory changes, and using the meeting notes for each customer, provide a new value proposition for each given the regulatory changes."
    logger.info(f"Running example query 3: {query3}")
    result3 = asyncio.run(run_query(query3))
    print(result3)