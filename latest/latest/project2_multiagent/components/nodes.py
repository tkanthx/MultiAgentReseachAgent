# nodes.py
from typing import Literal
from langgraph.types import Command
from langchain_core.messages import HumanMessage
from project2_multiagent.components.state import State
from project2_multiagent.components.prompts import plan_prompt, executor_prompt
from project2_multiagent.components.agents import web_search_agent, chart_agent, chart_summary_agent , internal_data_agent
from langchain_openai import ChatOpenAI
import json
from typing import Dict, Any

from project2_multiagent.utils.logger import logger

# Specialized LLM for planning and execution decisions, using o3 model with JSON output enforcement
logger.debug("Initializing reasoning_llm with o3 model")
reasoning_llm = ChatOpenAI(
    model="o3",
    model_kwargs={"response_format": {"type": "json_object"}},
)
logger.info("Reasoning LLM initialized successfully")

# Standard LLM for synthesis and summarization tasks
logger.debug("Initializing standard llm with gpt-4o")
llm = ChatOpenAI(model="gpt-4o")
logger.info("Standard LLM initialized successfully")

# Sentinel value representing the end of the workflow
END = "__end__"

# Maximum number of replan attempts per step to avoid infinite loops
MAX_REPLANS = 3


def planner_node(state: State) -> Command[Literal['executor']]:
    """
    Node for planning: Invokes the planner LLM to generate or update the execution plan.

    This node takes the current state, constructs a planning prompt, and calls the reasoning LLM.
    It parses the JSON response into a plan dictionary and updates the state accordingly.
    If a replan flag is set, it preserves the step; otherwise, it starts from step 1.

    Args:
        state (State): The current workflow state.

    Returns:
        Command: Updates the state with the new plan and routes to the executor node.

    Raises:
        ValueError: If the LLM response is not valid JSON.
    """
    logger.debug("Starting planner_node")
    prompt = plan_prompt(state)
    llm_reply = reasoning_llm.invoke([prompt])
    ########################
    logger.debug(f"Received LLM reply from planner: {llm_reply.content[:100]}...")
    try:
        content_str = llm_reply.content if isinstance(llm_reply.content, str) else str(llm_reply.content)
        parsed_plan = json.loads(content_str)
        logger.debug(f"Parsed plan: {parsed_plan}")
    except json.JSONDecodeError:
        logger.error(f"Planner returned invalid JSON:\n{llm_reply.content}")
        raise ValueError(f"Planner returned invalid JSON:\n{llm_reply.content}")
    ###########################
    replan = state.get("replan_flag", False)
    updated_plan: Dict[str, Any] = parsed_plan
    logger.info(f"Planning complete. Replan: {replan}, Plan keys: {list(updated_plan.keys())}")
    return Command(
        update={
            "plan": updated_plan,
            "messages": [HumanMessage(
                content=llm_reply.content,
                name="replan" if replan else "initial_plan")],
            "user_query": state.get("user_query", state["messages"][0].content),
            "current_step": 1 if not replan else state["current_step"],
            "replan_flag": state.get("replan_flag", False),
            "last_reason": "",
            "enabled_agents": state.get("enabled_agents"),
        },
        goto="executor",
    )


#def executor_node(state: State) -> Command[Literal["web_researcher", "data_researcher", "chart_generator", "synthesizer", "planner"]]:
def executor_node(state: State) -> Command[
        Literal["web_researcher", "data_researcher", "chart_generator", "synthesizer", "planner"]]:
    """
    Node for execution: Decides the next agent to invoke based on the plan and state.

    This node checks for recent replans, then invokes the executor LLM to parse the current step,
    decide on replanning, select the next agent, provide a reason and query. It handles replan limits
    and routes accordingly, advancing the step only if following the plan.

    Args:
        state (State): The current workflow state.

    Returns:
        Command: Updates the state with executor decisions and routes to the chosen node.

    Raises:
        ValueError: If the LLM response is not valid JSON.
    """
    logger.debug("Starting executor_node")
    plan: Dict[str, Any] = state.get("plan", {})
    step: int = state.get("current_step", 1)
    logger.debug(f"Current plan: {plan}, Step: {step}")
    if state.get("replan_flag"):
        planned_agent = plan.get(str(step), {}).get("agent")
        logger.info(f"Replan flag set, advancing to next planned agent: {planned_agent}")
        return Command(
            update={
                "replan_flag": False,
                "current_step": step + 1,
            },
            goto=planned_agent,
        )
    #####################
    llm_reply = reasoning_llm.invoke([executor_prompt(state)])
    logger.debug(f"Received LLM reply from executor: {llm_reply.content[:100]}...")
    try:
        content_str = llm_reply.content if isinstance(llm_reply.content, str) else str(llm_reply.content)
        parsed = json.loads(content_str)
        replan: bool = parsed["replan"]
        goto: str = parsed["goto"]
        reason: str = parsed["reason"]
        query: str = parsed["query"]
        logger.debug(f"Parsed executor decision: replan={replan}, goto={goto}, reason={reason[:50]}..., query={query[:50]}...")
    except Exception as exc:
        logger.error(f"Invalid executor JSON:\n{llm_reply.content}")
        raise ValueError(f"Invalid executor JSON:\n{llm_reply.content}") from exc
    ######################
    updates: Dict[str, Any] = {
        "messages": [HumanMessage(content=llm_reply.content, name="executor")],
        "last_reason": reason,
        "agent_query": query,
    }
    ######################
    replans: Dict[int, int] = state.get("replan_attempts", {}) or {}
    step_replans = replans.get(step, 0)
    if replan:
        if step_replans < MAX_REPLANS:
            replans[step] = step_replans + 1
            updates.update({
                "replan_attempts": replans,
                "replan_flag": True,
                "current_step": step,
            })
            logger.warning(f"Replanning for step {step} (attempt {step_replans + 1}/{MAX_REPLANS})")
            return Command(update=updates, goto="planner")
        else:
            next_agent = plan.get(str(step + 1), {}).get("agent", "synthesizer")
            updates["current_step"] = step + 1
            logger.warning(f"Max replans reached for step {step}, falling back to {next_agent}")
            return Command(update=updates, goto=next_agent)
    #######################
    planned_agent = plan.get(str(step), {}).get("agent")
    updates["current_step"] = step + 1 if goto == planned_agent else step
    updates["replan_flag"] = False
    logger.info(f"Execution decision: Goto {goto}, advancing step to {updates['current_step']}")
    return Command(update=updates, goto=goto)


def web_research_node(state: State) -> Command[Literal["executor"]]:
    """
    Node for web research: Invokes the web_search_agent to gather information.

    This node extracts the agent_query from state, runs the ReAct agent with it,
    and updates the messages with the agent's response, naming it for downstream use.
    It always routes back to the executor for the next decision.

    Args:
        state (State): The current workflow state containing agent_query.

    Returns:
        Command: Updates messages with research results and routes to executor.
    """
    logger.debug("Starting web_research_node")
    agent_query = state.get("agent_query")
    logger.debug(f"Web research query: {agent_query[:100]}...")
    result = web_search_agent.invoke({"messages": agent_query})
    result["messages"][-1] = HumanMessage(
        content=result["messages"][-1].content, name="web_researcher"
    )
    logger.info("Web research completed, updating messages")
    return Command(
        update={"messages": result["messages"]},
        goto="executor",
    )

def data_research_node(state: State) -> Command[Literal["executor"]]:
    """
    Node for internal data research: Queries Postgres (structured deals) and/or the Vector DB (meeting notes).

    This node forwards the executor-provided `agent_query` to the `internal_data_agent`, which may use:
      - `postgres_tool` for SQL over `public.sales_deals` (numeric/structured questions), and/or
      - `vector_tool` for semantic search over meeting notes (qualitative/themes/concerns).

    The agent decides which tool(s) to call based on the query and returns a consolidated result.
    The node then wraps the agent's final message with the name `data_researcher` and routes
    control back to the executor for the next decision (e.g., charting or synthesis).

    Args:
        state (State): The current workflow state containing the `agent_query` text and prior messages.

    Returns:
        Command: Updates `messages` with the agent's output and routes to the `executor`.
                 If no query is present, it logs a warning and still returns to the executor.
    """
    logger.debug("Starting data_research_node")

    agent_query = state.get("agent_query")
    if not agent_query:
        logger.warning("No agent_query found in state; skipping internal data research.")
        return Command(update={}, goto="executor")

    preview = agent_query if isinstance(agent_query, str) else str(agent_query)
    logger.debug(f"Data research query preview: {preview[:200]}...")
    messages = []
    # Invoke the internal data agent (can call postgres_tool / vector_tool / both)
    result = internal_data_agent.invoke({"messages": agent_query})

    # Ensure the final message is attributed to this agent for downstream filters
    if result.get("messages"):
        result["messages"][-1] = HumanMessage(
            content=result["messages"][-1].content,
            name="data_researcher",
        )

    logger.info("Data research completed, updating messages and returning to executor")
    # messages.append(result.get("messages", []))
    return Command(update={"messages": result.get("messages", [])}, goto="executor")

def _build_chart_user_message(state: State) -> HumanMessage:
    """
    Construct a single, clean user message for the chart agent.
    Prefer the latest researcher output; fall back to any agent text found.
    """
    # Try to grab the most recent data-bearing message from data_researcher or web_researcher

    msgs = state.get("messages", []) or []
    text_chunks = []
    for m in reversed(msgs):
        name = getattr(m, "name", None)
        content = m.content
        if isinstance(content, list):
            # Some tool/LLM messages may carry list content (e.g., images); flatten to string
            content = "\n".join(str(part) for part in content)
        if isinstance(content, str) and name in { "web_researcher"}:
            text_chunks.append(content)
            break  # take the most recent one

    # If nothing found, try agent_query
    if not text_chunks:
        aq = state.get("agent_query")
        if isinstance(aq, list):
            aq = "\n".join(str(x) for x in aq)
        if isinstance(aq, str) and aq.strip():
            text_chunks.append(aq.strip())

    # Final fallback
    if not text_chunks:
        text_chunks.append("Create a simple placeholder chart (e.g., [1,2,3]) and save as ./chart_output.png.")

    user_msg = (
        "Using the provided context below, generate exactly one chart and save it to ./chart_output.png. "
        "Remember: headless matplotlib only; do not call plt.show().\n\n"
        "Context:\n"
        f"{text_chunks[0]}"
    )
    return HumanMessage(content=user_msg)

def chart_node(state: State) -> Command[Literal["chart_summarizer"]]:
    """
    Node for chart generation: Invokes the chart_agent to create visualizations.

    This node passes the full state to the chart_agent, which executes Python code
    to generate and save charts. It updates messages with the agent's output and
    routes to the chart summarizer for captioning.

    Args:
        state (State): The current workflow state, including research data for charting.

    Returns:
        Command: Updates messages with chart metadata and routes to chart_summarizer.
    """
    logger.debug("Starting chart_node")
    result = chart_agent.invoke(state)
    result["messages"][-1] = HumanMessage(
        content=result["messages"][-1].content, name="chart_generator"
    )
    logger.info("Chart generation completed, routing to summarizer")
    return Command(
        update={"messages": result["messages"]},
        goto="chart_summarizer",
    )

# def chart_node(state: State) -> Command[Literal["chart_summarizer"]]:
#     """
#     Node for chart generation: Invokes the chart_agent to create visualizations.
#
#     This node constructs a single sanitized HumanMessage for the chart agent (to avoid message
#     coercion issues), runs the agent, tags the final message as 'chart_generator', and routes to
#     the chart summarizer.
#     """
#     logger.debug("Starting chart_node")
#
#     # Build a clean input for the chart agent (DO NOT pass entire state)
#     chart_input = {"messages": [_build_chart_user_message(state)]}
#
#     result = chart_agent.invoke(chart_input)
#
#     # Tag the final message so downstream filters can pick it up
#     if result.get("messages"):
#         result["messages"][-1] = HumanMessage(
#             content=result["messages"][-1].content, name="chart_generator"
#         )
#
#     logger.info("Chart generation completed, routing to summarizer")
#     return Command(
#         update={"messages": result.get("messages", [])},
#         goto="chart_summarizer",
#     )

def chart_summary_node(state: State) -> Command[Literal[END]]:
    """
    Node for chart summarization: Invokes the chart_summary_agent to caption charts.

    This node runs the summarizer on the state (including chart path/notes), extracts
    the final message as the final_answer, and terminates the workflow.

    Args:
        state (State): The current workflow state with chart generation output.

    Returns:
        Command: Updates with summary as final_answer and routes to END.
    """
    logger.debug("Starting chart_summary_node")
    result = chart_summary_agent.invoke(state)
    summary_content = result["messages"][-1].content
    logger.info(f"Chart summarization completed: {summary_content[:100]}...")
    return Command(
        update={
            "messages": result["messages"],
            "final_answer": summary_content,
        },
        goto=END,
    )


def synthesizer_node(state: State) -> Command[Literal[END]]:
    """
    Node for text synthesis: Generates a concise final answer from research results.

    This node filters relevant messages, constructs a synthesis prompt with instructions
    for concise, cited responses, invokes the LLM, and sets the output as final_answer.
    It handles list-type responses and terminates the workflow.

    Args:
        state (State): The current workflow state with agent messages.

    Returns:
        Command: Updates with synthesized answer as final_answer and routes to END.
    """
    logger.debug("Starting synthesizer_node")
    relevant_msgs = [
        m.content for m in state.get("messages", [])
        if getattr(m, "name", None) in ("web_researcher", "chart_generator", "chart_summarizer")
    ]
    logger.debug(f"Filtered {len(relevant_msgs)} relevant messages for synthesis")
    user_question = state.get("user_query", state.get("messages", [{}])[0].content if state.get("messages") else "")
    synthesis_instructions = (
        "You are the Synthesizer. Use the context below to directly answer the user's question. "
        "Perform any lightweight calculations, comparisons, or inferences required. "
        "Do not invent facts not supported by the context. If data is missing, say what's missing and, if helpful, "
        "offer a clearly labeled best-effort estimate with assumptions.\n\n"
        f"Produce a concise response that fully answers the question, with the following guidance:\n"
        "- Start with the direct answer (one short paragraph or a tight bullet list).\n"
        "- Include key figures from any 'Results:' tables (e.g., totals, top items).\n"
        "- If any message contains citations, include them as a brief 'Citations: [...]' line.\n"
        "- Keep the output crisp; avoid meta commentary or tool instructions."
    )
    summary_prompt = [
        HumanMessage(content=(
                f"User question: {user_question}\n\n"
                f"{synthesis_instructions}\n\n"
                f"Context:\n\n" + "\n\n---\n\n".join(relevant_msgs)
        ))
    ]
    logger.debug("Invoking LLM for synthesis")
    llm_reply = llm.invoke(summary_prompt)
    reply_content = llm_reply.content
    if isinstance(reply_content, list):
        reply_text = "".join([c if isinstance(c, str) else str(c) for c in reply_content])
    else:
        reply_text = str(reply_content)
    answer = reply_text.strip()
    logger.info(f"Synthesis completed. Answer length: {len(answer)} characters")
    return Command(
        update={
            "final_answer": answer,
            "messages": [HumanMessage(content=answer, name="synthesizer")],
        },
        goto=END,
    )

