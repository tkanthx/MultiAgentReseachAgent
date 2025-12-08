# prompts.py
import json
from typing import Dict, Any


from langchain_core.messages import HumanMessage, SystemMessage

from project2_multiagent.configs.agent import MAX_REPLANS
from project2_multiagent.utils.logger import logger
from project2_multiagent.utils.agent import format_agent_list_for_planning, format_agent_guidelines_for_planning, _get_enabled_agents, \
    format_agent_guidelines_for_executor
from langchain_core.prompts import PromptTemplate



def get_prompt_template(prompt: str) -> PromptTemplate:
    return PromptTemplate(
        input_variables=["input", "agent_scratchpad", "tool_names", "tool_descriptions"],
        template=prompt
    )



def agent_system_prompt(system_prompt: str) -> SystemMessage:
    """
    Creates a SystemMessage for agent prompts.

    This function wraps the provided system prompt string into a LangChain SystemMessage object,
    which is used to define the behavior and instructions for ReAct agents created with create_react_agent.

    Args:
        system_prompt (str): The raw system prompt text describing the agent's role and rules.

    Returns:
        SystemMessage: A LangChain SystemMessage object ready for use in agent initialization.
    """
    logger.debug("Creating SystemMessage from system prompt")
    system_message = SystemMessage(content=system_prompt)
    logger.debug("SystemMessage created successfully")
    return system_message


def plan_prompt(state: dict) -> HumanMessage:
    """
    Generates a prompt for the planner LLM to create or update an execution plan.

    This function constructs a HumanMessage prompt based on the current state, including the user query,
    previous messages, and any existing plan. It instructs the LLM to output a JSON-structured plan
    outlining steps with agents and descriptions. Note: This is a placeholder; in a full implementation,
    it would include detailed prompt templating logic referencing state elements like user_query and messages.

    Args:
        state (dict): The current workflow state containing user_query, messages, plan, etc.

    Returns:
        HumanMessage: A LangChain HumanMessage with the formatted planning prompt.
    """
    logger.debug("Starting plan_prompt generation")
    replan_flag = state.get("replan_flag", False)
    user_query = state.get("user_query", state["messages"][0].content)
    prior_plan = state.get("plan") or {}
    replan_reason = state.get("last_reason", "")
    logger.debug(f"Extracted state values: replan_flag={replan_flag}, user_query='{user_query[:50]}...', prior_plan keys={list(prior_plan.keys())}")

    # Get agent descriptions dynamically
    agent_list = format_agent_list_for_planning(state)
    logger.info(f"Formatted agent list:\n{agent_list}")
    agent_guidelines = format_agent_guidelines_for_planning(state)
    logger.info(f"Formatted agent guidelines:\n{agent_guidelines}")

    enabled_list = _get_enabled_agents(state)
    logger.info(f"Enabled agents: {enabled_list}")

    # Build planner agent enum based on enabled agents
    # enabled_for_planner = [
    #     a for a in enabled_list
    #     if a in ("web_researcher", "data_researcher", "chart_generator", "synthesizer")
    # ]
    enabled_for_planner = [
        a for a in enabled_list
        if a in ("web_researcher",  "data_researcher", "chart_generator", "synthesizer")
        # if a in ("web_researcher", "chart_generator", "synthesizer")
    ]
    # planner_agent_enum = " | ".join(enabled_for_planner) or "web_researcher | data_researcher | chart_generator | synthesizer"
    planner_agent_enum = " | ".join(
        enabled_for_planner) or "web_researcher | data_researcher | chart_generator | synthesizer"
        # enabled_for_planner) or "web_researcher | chart_generator | synthesizer"
    logger.info(f"Planner agent enum: {planner_agent_enum}")

    prompt = f"""
            You are the **Planner** in a multi‑agent system.  Break the user's request
            into a sequence of numbered steps (1,2,3, …).  **There is no hard limit on
            step count** as long as the plan is concise and each step has a clear goal.

            You may decompose the user's query into sub-queries, each of which is a
            separate step.  Break the query into the smallest possible sub-queries
            so that each sub-query is answerable with a single data source.
            For example, if the user's query is "What were the key
            action items in the last quarter, and what was a recent news story for
            each of them?", you may break it into steps:

            1. Fetch the key action items in the last quarter.
            2. Fetch a recent news story for the first action item.
            3. Fetch a recent news story for the second action item.
            4. Fetch a recent news story for the last action item

            Here is a list of available agents you can call upon to execute the tasks in your plan. You may call only one agent per step.

            {agent_list}

            Return **ONLY** valid JSON (no markdown, no explanations) in this form:

            {{
            "1": {{
                "agent": "{planner_agent_enum}",
                "action": "string",
            }},
            "2": {{ ... }},
            "3": {{ ... }}
            }}

            Guidelines:
            {agent_guidelines}
            """

    if replan_flag:
        prompt += f"""
            The current plan needs revision because: {replan_reason}

            Current plan:
            {json.dumps(prior_plan, indent=2)}

            When replanning:
            - Focus on UNBLOCKING the workflow rather than perfecting it.
            - Only modify steps that are truly preventing progress.
            - Prefer simpler, more achievable alternatives over complex rewrites.
            """
        logger.debug("Added replan-specific content to prompt")
    else:
        prompt += "\nGenerate a new plan from scratch."
        logger.debug("Added new plan instruction to prompt")

    prompt += f'\nUser query: "{user_query}"'
    logger.info(f"Final planning prompt length: {len(prompt)} characters")
    logger.info("Generated planning prompt")
    return HumanMessage(content=prompt)


def executor_prompt(state: dict) -> HumanMessage:
    """
    Generates a prompt for the executor LLM to decide the next action.

    This function builds a HumanMessage prompt for the executor, incorporating the current plan,
    step, previous messages, and agent results. It asks the LLM to output JSON with decisions on
    replanning, next agent, reason, and query. Note: This is a placeholder; full logic would
    serialize the plan and recent messages into the prompt.

    Args:
        state (dict): The current workflow state including plan, current_step, messages, etc.

    Returns:
        HumanMessage: A LangChain HumanMessage with the formatted execution prompt.
    """
    logger.debug("Starting executor_prompt generation")
    step = int(state.get("current_step", 0))
    latest_plan: Dict[str, Any] = state.get("plan") or {}
    plan_block: Dict[str, Any] = latest_plan.get(str(step), {})
    max_replans = MAX_REPLANS
    attempts = (state.get("replan_attempts", {}) or {}).get(step, 0)
    logger.debug(f"Extracted state values: step={step}, plan_block={plan_block}, attempts={attempts}")

    # Get agent guidelines dynamically
    executor_guidelines = format_agent_guidelines_for_executor(state)
    logger.debug(f"Formatted executor guidelines:\n{executor_guidelines}")
    plan_agent = plan_block.get("agent", "web_researcher")
    logger.debug(f"Planned agent for step {step}: {plan_agent}")

    messages_tail = (state.get("messages") or [])[-4:]
    logger.debug(f"Recent messages tail length: {len(messages_tail)}")

    #enabled_agents = [a for a in _get_enabled_agents(state) if a in ['web_researcher', 'data_researcher', 'chart_generator', 'chart_summarizer', 'synthesizer']] + ['planner']
    enabled_agents = [a for a in _get_enabled_agents(state) if
                    #   a in ['web_researcher', "data_researcher", 'chart_generator', 'chart_summarizer',
                        # a in ['web_researcher', 'chart_generator', 'chart_summarizer',
                            'synthesizer'] + ['planner']

    executor_prompt_text = f"""
            You are the **executor** in a multi‑agent system with these agents:
            `{'`, `'.join(sorted(set(enabled_agents)))}`.

            **Tasks**
            1. Decide if the current plan needs revision.  → `"replan_flag": true|false`
            2. Decide which agent to run next.             → `"goto": "<agent_name>"`
            3. Give one‑sentence justification.            → `"reason": "<text>"`
            4. Write the exact question that the chosen agent should answer
                                                        → "query": "<text>"

            **Guidelines**
            {executor_guidelines}
            - After **{MAX_REPLANS}** failed replans for the same step, move on.
            - If you *just replanned* (replan_flag is true) let the assigned agent try before
            requesting another replan.

            Respond **only** with valid JSON (no additional text):

            {{
            "replan": <true|false>,
            "goto": "<{'|'.join(enabled_agents)}>",
            "reason": "<1 sentence>",
            "query": "<text>"
            }}

            **PRIORITIZE FORWARD PROGRESS:** Only replan if the current step is completely blocked.
            1. If any reasonable data was obtained that addresses the step's core goal, set `"replan": false` and proceed.
            2. Set `"replan": true` **only if** ALL of these conditions are met:
            • The step has produced zero useful information
            • The missing information cannot be approximated or obtained by remaining steps
            • `attempts < {max_replans}`
            3. When `attempts == {max_replans}`, always move forward (`"replan": false`).

            ### Decide `"goto"`
            - If `"replan": true` → `"goto": "planner"`.
            - If current step has made reasonable progress → move to next step's agent.
            - Otherwise execute the current step's assigned agent (`{plan_agent}`).

            ### Build `"query"`
            Write a clear, standalone instruction for the chosen agent. If the chosen agent
            is `web_researcher` or `cortex_researcher`, the query should be a standalone question,
            written in plain english, and answerable by the agent.

            Ensure that the query uses consistent language as the user's query.

            Context you can rely on
            - User query ..............: {state.get("user_query")}
            - Current step index ......: {step}
            - Current plan step .......: {plan_block}
            - Just‑replanned flag .....: {state.get("replan_flag")}
            - Previous messages .......: {messages_tail}

            Respond **only** with JSON, no extra text.
            """
    logger.debug(f"Final executor prompt length: {len(executor_prompt_text)} characters")
    return HumanMessage(
        content=executor_prompt_text
    )