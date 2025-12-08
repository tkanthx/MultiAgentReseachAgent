from langgraph.graph import START, StateGraph, END
import sys
from pathlib import Path

# Add parent directories to path for imports
# This adds .../latest/latest/ to the path so imports like "from MCP.project3_multiagent..." work
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from MCP.project3_multiagent.components.nodes import (
    planner_node,
    executor_node,
    web_research_node,
    chart_node,
    chart_summary_node,
    synthesizer_node,
    data_research_node,
)
from MCP.project3_multiagent.components.state import State
from MCP.project3_multiagent.utils.logger import logger


def build_graph() -> StateGraph:
    """
    Builds and compiles the LangGraph workflow for the multi-agent system.

    This function:
      - Creates a StateGraph instance with the workflow state type
      - Registers all workflow nodes (planner, executor, agent nodes, synthesizer)
      - Defines the entry edge (START -> planner)
      - Compiles the workflow into an executable graph
      - Logs and prints the Mermaid syntax representation of the workflow

    Returns:
        StateGraph: The compiled workflow graph ready for invocation.
    """
    logger.debug("Starting build_graph function")
    workflow = StateGraph(State)
    logger.debug("Created StateGraph instance")

    # Core orchestration nodes
    workflow.add_node("planner", planner_node)
    logger.debug("Added 'planner' node")

    workflow.add_node("executor", executor_node)
    logger.debug("Added 'executor' node")

    # Agent nodes
    workflow.add_node("web_researcher", web_research_node)
    logger.debug("Added 'web_researcher' node")

    workflow.add_node("data_researcher", data_research_node)
    logger.debug("Added 'data_research_node' node")

    workflow.add_node("chart_generator", chart_node)
    logger.debug("Added 'chart_generator' node")

    workflow.add_node("chart_summarizer", chart_summary_node)
    logger.debug("Added 'chart_summarizer' node")

    workflow.add_node("synthesizer", synthesizer_node)
    logger.debug("Added 'synthesizer' node")

    # Initial edge
    workflow.add_edge(START, "planner")
    logger.debug("Added edge from START to 'planner'")

    # Compile workflow
    compiled_workflow = workflow.compile()
    mermaid_syntax = compiled_workflow.get_graph(xray=True).draw_mermaid()

    # Print Mermaid for quick visualization
    print(mermaid_syntax)

    logger.info("Workflow graph compiled successfully")
    logger.debug("Finished build_graph function with Mermaid syntax:\n%s", mermaid_syntax)

    return compiled_workflow