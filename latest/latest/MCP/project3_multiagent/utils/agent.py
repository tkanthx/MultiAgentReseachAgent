from typing import Dict, Any, List

from MCP.project3_multiagent.components.state import State
from MCP.project3_multiagent.configs.agent import agent_config, base_line_agents as baseline
from project2_multiagent.utils.logger import logger


def get_agent_descriptions() -> Dict[str, Dict[str, Any]]:
    """
    Retrieve the configuration dictionary containing descriptions and details for all available agents.

    This function loads the agent configuration from the module-level `agent_config` and returns it
    directly. The configuration includes keys for each agent (e.g., 'web_researcher', 'chart_generator')
    with nested dictionaries containing attributes such as 'capability', 'use_when', and 'position_requirement'.

    Returns:
        Dict[str, Dict[str, Any]]: A dictionary where keys are agent names and values are dictionaries
        with agent-specific details.
    """
    logger.debug("Fetching agent descriptions from config")
    descriptions = agent_config
    logger.debug(f"Retrieved {len(descriptions)} agent descriptions")
    return descriptions


def _get_enabled_agents(state: State | None = None) -> List[str]:
    """Return enabled agents; if absent, use baseline/default.

    This internal helper function determines the list of enabled agents based on the provided state.
    It supports both dictionary-style (with .get()) and attribute-style access to the state's 'enabled_agents'
    field. If no state is provided or the field is invalid/empty, it falls back to a predefined baseline
    list of agents. It also filters the provided list to only include allowed agent names, preventing
    invalid agents from being used.

    Args:
        state (State | None, optional): The current workflow state object. Defaults to None.

    Returns:
        List[str]: A list of enabled agent names as strings (e.g., ['web_researcher', 'synthesizer']).
    """
    #baseline = ["web_researcher", "data_researcher","chart_generator", "chart_summarizer", "synthesizer"]
    logger.debug(f"Baseline agents: {baseline}")
    if not state:
        logger.debug("No state provided, returning baseline agents")
        return baseline
    val = state.get("enabled_agents") if hasattr(state, "get") else getattr(state, "enabled_agents", None)
    logger.debug(f"Retrieved enabled_agents from state: {val}")

    if isinstance(val, list) and val:
        allowed = {"web_researcher", "data_researcher", "chart_generator", "chart_summarizer", "synthesizer"}
        logger.debug(f"Allowed agents: {allowed}")
        filtered = [a for a in val if a in allowed]
        logger.debug(f"Filtered enabled agents: {filtered}")
        return filtered
    logger.debug("Invalid or empty enabled_agents, falling back to baseline")
    return baseline


def format_agent_list_for_planning(state: State | None = None) -> str:
    """
    Format a bulleted list of enabled agent descriptions for inclusion in the planning prompt.

    This function generates a human-readable string listing only the enabled agents, including their
    names and capabilities. It fetches agent descriptions, determines enabled agents based on the state,
    and formats each as a bullet point (e.g., "  • `web_researcher` – Conducts web searches...").
    If no state is provided, it uses the baseline set of agents.

    Args:
        state (State | None, optional): The current workflow state object. Defaults to None.

    Returns:
        str: A newline-separated string of bulleted agent descriptions, or an empty string if no
        enabled agents are found.
    """
    logger.debug("Starting format_agent_list_for_planning")
    descriptions = get_agent_descriptions()
    enabled_list = _get_enabled_agents(state)
    logger.debug(f"Enabled agents for planning: {enabled_list}")
    agent_list = []

    for agent_key, details in descriptions.items():
        if agent_key not in enabled_list:
            continue
        agent_list.append(f"  • `{agent_key}` – {details['capability']}")
        logger.debug(f"Added agent to list: {agent_key}")

    formatted = "\n".join(agent_list)
    logger.debug(f"Formatted agent list:\n{formatted}")
    return formatted


def format_agent_guidelines_for_planning(state: State | None = None) -> str:
    """
    Format usage guidelines for enabled agents specifically tailored for the planning prompt.

    This function creates a set of conditional guidelines on when and how to use each enabled agent
    during the planning phase. It includes distinctions between researcher types (e.g., cortex vs. web),
    specific rules for chart generation (including position requirements and data inclusion), and
    default fallback to the synthesizer. Guidelines are only generated for enabled agents and are
    formatted as a list of instructional sentences.

    Args:
        state (State | None, optional): The current workflow state object. Defaults to None.

    Returns:
        str: A newline-separated string of agent usage guidelines, or an empty string if no
        enabled agents require guidelines.
    """
    logger.debug("Starting format_agent_guidelines_for_planning")
    descriptions = get_agent_descriptions()
    enabled = set(_get_enabled_agents(state))
    logger.debug(f"Enabled agents for guidelines: {enabled}")
    guidelines = []

    if "web_researcher" in enabled:
        guidelines.append(f"- Use `web_researcher` for {descriptions['web_researcher']['use_when'].lower()}.")
        logger.debug("Added web_researcher guideline")

    # Data researcher (Postgres + Vector DB)
    if "data_researcher" in enabled:
        data_desc = descriptions["data_researcher"]
        guidelines.append(f"- Use `data_researcher` when {data_desc['use_when'].lower()}.")
        # Clear decomposition guidance for hybrid queries
        guidelines.append(
            "- For hybrid internal queries: split into steps — "
            "first query Postgres to filter/aggregate structured deals; then query the Vector DB to enrich with meeting-note insights."
        )
        # Guardrails to avoid hallucination
        guidelines.append(
            "- When planning `data_researcher` steps, reference only the documented schema "
            "(table `public.sales_deals` columns; vector `metadata` fields) and avoid inventing fields."
        )
        logger.debug("Added data_researcher guideline")

    # Chart generator specific rules
    if "chart_generator" in enabled:
        chart_desc = descriptions['chart_generator']
        cs_hint = " A `chart_summarizer` should be used to summarize the chart." if "chart_summarizer" in enabled else ""
        guidelines.append(
            f"- **Include `chart_generator` _only_ if {chart_desc['use_when'].lower()}**. If included, `chart_generator` must be {chart_desc['position_requirement'].lower()}. Visualizations should include all of the data from the previous steps that is reasonable for the chart type.{cs_hint}")
        logger.debug("Added chart_generator guideline")

    # Synthesizer default
    if "synthesizer" in enabled:
        synth_desc = descriptions['synthesizer']
        guidelines.append(
            f"  – Otherwise use `synthesizer` as {synth_desc['position_requirement'].lower()}, and be sure to include all of the data from the previous steps.")
        logger.debug("Added synthesizer guideline")

    formatted = "\n".join(guidelines)
    logger.debug(f"Formatted planning guidelines:\n{formatted}")
    return formatted


def format_agent_guidelines_for_executor(state: State | None = None) -> str:
    """
    Format usage guidelines for researcher agents tailored for the executor prompt.

    This function generates concise guidelines focused on researcher agents (web and cortex) for
    use in the executor phase, specifying when to invoke each based on their configured 'use_when'
    criteria. It only includes guidelines for enabled agents and formats them as a simple list
    of conditional instructions. Non-researcher agents (e.g., chart_generator, synthesizer) are
    not covered here, as they are handled differently in execution.

    Args:
        state (State | None, optional): The current workflow state object. Defaults to None.

    Returns:
        str: A newline-separated string of researcher usage guidelines, or an empty string if no
        relevant enabled agents are found.
    """
    logger.debug("Starting format_agent_guidelines_for_executor")
    descriptions = get_agent_descriptions()
    enabled = _get_enabled_agents(state)
    logger.debug(f"Enabled agents for executor: {enabled}")
    guidelines = []

    if "web_researcher" in enabled:
        web_desc = descriptions['web_researcher']
        guidelines.append(f"- Use `\"web_researcher\"` when {web_desc['use_when'].lower()}.")
        logger.debug("Added web_researcher executor guideline")

    if "data_researcher" in enabled:
        data_desc = descriptions["data_researcher"]
        guidelines.append(f"- Use `\"data_researcher\"` when {data_desc['use_when'].lower()}.")
        guidelines.append(
            "- Prefer SQL over `public.sales_deals` for numeric/structured questions; "
            "use Vector DB search for qualitative/themes/concerns in meeting notes; "
            "for hybrid requests, run SQL first to narrow candidates, then enrich with vector results."
        )
        guidelines.append(
            "- Only reference documented columns and metadata fields; do not invent schema."
        )
        logger.debug("Added data_researcher executor guideline")

    formatted = "\n".join(guidelines)
    logger.debug(f"Formatted executor guidelines:\n{formatted}")
    return formatted