# graph.py
from langgraph.graph import START, StateGraph, END
from project2_multiagent.components.nodes import planner_node, executor_node, web_research_node, chart_node, chart_summary_node, synthesizer_node
from project2_multiagent.components.state import State
from project2_multiagent.utils.logger import logger


def build_graph() -> StateGraph:
    """
    Builds and compiles the LangGraph workflow for the multi-agent system.

    This function creates a StateGraph, adds all necessary nodes (planner, executor, agents),
    sets the entry point from START to planner, and compiles the graph for execution.

    Returns:
        StateGraph: The compiled workflow graph ready for invocation.
    """
    logger.debug("Starting build_graph function")
    workflow = StateGraph(State)
    logger.debug("Created StateGraph instance")

    workflow.add_node("planner", planner_node)
    logger.debug("Added 'planner' node")

    workflow.add_node("executor", executor_node)
    logger.debug("Added 'executor' node")

    workflow.add_node("web_researcher", web_research_node)
    logger.debug("Added 'web_researcher' node")

    workflow.add_node("chart_generator", chart_node)
    logger.debug("Added 'chart_generator' node")

    workflow.add_node("chart_summarizer", chart_summary_node)
    logger.debug("Added 'chart_summarizer' node")

    workflow.add_node("synthesizer", synthesizer_node)
    logger.debug("Added 'synthesizer' node")

    workflow.add_edge(START, "planner")
    logger.debug("Added edge from START to 'planner'")

    compiled_workflow = workflow.compile()
    mermaid_syntax = compiled_workflow.get_graph(xray=True).draw_mermaid()
    print(mermaid_syntax)
    logger.info("Workflow graph compiled successfully")
    logger.debug("Finished build_graph function",mermaid_syntax)

    return compiled_workflow