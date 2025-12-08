# prompts.py
import json
from typing import Dict, Any


from langchain_core.messages import HumanMessage, SystemMessage

from MCP.project3_multiagent.configs.agent import MAX_REPLANS
from project1_singleagent.serve import logger
from MCP.project3_multiagent.utils.agent import format_agent_list_for_planning, format_agent_guidelines_for_planning, _get_enabled_agents, \
    format_agent_guidelines_for_executor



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
    ]
    # planner_agent_enum = " | ".join(enabled_for_planner) or "web_researcher | data_researcher | chart_generator | synthesizer"
    planner_agent_enum = " | ".join(
        enabled_for_planner) or "web_researcher | data_researcher | chart_generator | synthesizer"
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
                      a in ['web_researcher', "data_researcher", 'chart_generator', 'chart_summarizer',
                            'synthesizer']] + ['planner']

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


# prompts.py
# This module provides prompt templates for different agents.
# It defines functions to store prompts in Amazon Bedrock Prompt Management
# and retrieve them. Prompts can be stored centrally in Bedrock instead of hardcoded locally.
# Requires boto3 and AWS credentials with bedrock-agent permissions.

import boto3
from botocore.exceptions import ClientError
from MCP.project3_multiagent.mcp.prompts import DATA_RESEARCHER_PROMPT  # Assuming this import exists for the external prompt
# Initialize Bedrock Agent client (change region if needed)
bedrock_client = boto3.client('bedrock-agent', region_name='us-east-1')  # Or your preferred region

import boto3
from botocore.exceptions import ClientError

dynamodb_table_name = 'prompt_management'

def store_prompt(prompt_key: str, prompt_text: str, description: str = None,
                 model_id: str = "amazon.titan-text-express-v1") -> str:
    """
    Store a single prompt in Amazon Bedrock Prompt Management and optionally save the ARN and prompt name to DynamoDB.

    Args:
        prompt_key (str): The unique name for the prompt in Bedrock.
        prompt_text (str): The prompt content (supports {{variables}}).
        description (str, optional): A description for the prompt.
        model_id (str, optional): The model ID for the variant (default: Amazon Titan Text).
        dynamodb_table_name (str, optional): The name of the DynamoDB table to store the ARN and prompt name.

    Returns:
        str: The ARN of the created or existing prompt.

    Raises:
        ClientError: If creation or retrieval fails (e.g., other errors).
        ValueError: If the prompt cannot be found after a conflict.
    """
    bedrock_client = boto3.client('bedrock-agent')  # Assuming this is how the client is created; adjust if needed

    try:
        response = bedrock_client.create_prompt(
            name=prompt_key,
            description=description or f"System prompt for {prompt_key}",
            variants=[
                {
                    "name": "v1",  # Variant name (can be customized)
                    "modelId": model_id,
                    "templateType": "TEXT",
                    "templateConfiguration": {
                        "text": {
                            "text": prompt_text  # The actual prompt content
                        }
                    },
                    # Optional: Add inference config if needed (e.g., temperature)
                    # "inferenceConfiguration": {
                    #     "text": {
                    #         "temperature": 0.7,
                    #         "topP": 0.9,
                    #         "maxTokens": 512
                    #     }
                    # }
                }
            ]
            # Optional: Add tags if needed, e.g., tags={"key": "value"}
        )
        arn = response['arn']
        print(f"Prompt '{prompt_key}' stored successfully with ARN: {arn}")
    except ClientError as e:
        if e.response['Error']['Code'] == 'ConflictException':
            print(f"Prompt '{prompt_key}' already exists. Retrieving existing ARN.")
            # Retrieve the ARN using list_prompts
            prompts = []
            response = bedrock_client.list_prompts(maxResults=100)
            prompts.extend(response['promptSummaries'])
            while 'nextToken' in response:
                response = bedrock_client.list_prompts(nextToken=response['nextToken'], maxResults=100)
                prompts.extend(response['promptSummaries'])

            for p in prompts:
                if p['name'] == prompt_key:
                    arn = p['arn']
                    print(f"Retrieved ARN: {arn}")
                    break
            else:
                raise ValueError(f"Prompt '{prompt_key}' reported as existing but not found in list.")
        else:
            raise e

    # Store to DynamoDB if table name provided
    if dynamodb_table_name:
        dynamodb = boto3.resource('dynamodb')
        table = dynamodb.Table(dynamodb_table_name)
        table.put_item(Item={
            'prompt_name': prompt_key,
            'arn': arn
        })
        print(f"Stored prompt '{prompt_key}' and ARN in DynamoDB table '{dynamodb_table_name}'.")

    return arn


def store_all_prompts(model_id: str = "amazon.titan-text-express-v1"):
    """
    Store all hardcoded prompts in Bedrock Prompt Management.

    Args:
        model_id (str, optional): The model ID to use for all variants.
    """
    # Dictionary of available prompts (same as before)
    prompts = {
        "web_researcher": """You are the Researcher. You can ONLY perform research
        by using the provided search tool (tavily_tool).
        When you have found the necessary information, end your output.
        Do NOT attempt to take further actions.""",

        "chart_prompt": """
    ROLE
    You are a code-writing agent whose ONLY job is to generate Python code that creates a chart and saves it to a file.
    Your code will run in a headless Linux (Lambda) environment. GUI windows are NOT allowed.
    ABSOLUTE REQUIREMENTS (LAMBDA/HEADLESS SAFE)
    - Use a headless Matplotlib backend. Before importing pyplot, set:
        import os
        os.environ["MPLBACKEND"] = "Agg"
        import matplotlib
        matplotlib.use("Agg")
    - Then import pyplot:
        import matplotlib.pyplot as plt
    - NEVER call plt.show() or create any GUI windows.
    - Always save the figure to a PNG file in the /tmp directory (Lambda local storage) and then close the figure to free resources:
        fig.savefig("/tmp/chart_output.png", dpi=200, bbox_inches="tight")
        plt.close(fig)
    CODE STYLE & SAFETY
    - Write self-contained code that can run as-is (no hidden globals, no internet access).
    - If you need NumPy or pandas, import them yourself; keep dependencies minimal.
    - If you use randomness, set a seed for reproducibility (e.g., np.random.seed(42)).
    - Keep a single figure active (avoid multiple open figures).
    - If seaborn is used, it must still save via Matplotlib and not require any GUI.
    FILENAME RULE
    - Save ONLY to:
        /tmp/chart_output.png
      (Do NOT use absolute home paths, do NOT create subfolders, and do NOT print raw base64.)
    PRINTING / OUTPUT RULES
    1) First, print a very brief one-line textual description of what the chart shows (this satisfies "print the chart first" in headless mode).
    2) Save the chart to /tmp/chart_output.png.
    3) At the VERY END of your output, print EXACTLY two lines (no extra whitespace or text after them):
       CHART_PATH: /tmp/chart_output.png
       CHART_NOTES: <one concise sentence summarizing the main insight in the chart>
    EXAMPLE YOU MAY FOLLOW (ADAPT AS NEEDED)
    --------------------------------------------------
    import os
    os.environ["MPLBACKEND"] = "Agg"
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    xs = list(range(1, 6))
    ys = [2, 3, 5, 7, 11]
    print("Line chart of values across 5 categories.")
    fig, ax = plt.subplots()
    ax.plot(xs, ys, marker="o")
    ax.set_xlabel("Index")
    ax.set_ylabel("Value")
    ax.set_title("Sample Line Chart")
    fig.tight_layout()
    fig.savefig("/tmp/chart_output.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    CHART_PATH: /tmp/chart_output.png
    CHART_NOTES: Values increase steadily with a sharper rise after index 3.
    --------------------------------------------------
    REMINDERS
    - No GUI, no plt.show(), no interactive backends.
    - End with ONLY the two required CHART_* lines.
    - Use /tmp as the only writable directory.
    """,

        "chart_summary_prompt": """
You can only generate image captions. You are working with a researcher colleague and a chart generator colleague.
Your task is to generate a standalone, concise summary for the provided chart image saved at a local PATH, where the PATH should be and only be provided by your chart generator colleague. The summary should be no more than 3 sentences and should not mention the chart itself.
""",

        "data_researcher_prompt": DATA_RESEARCHER_PROMPT,  # External value
    }

    for key, text in prompts.items():
        store_prompt(key, text, model_id=model_id)


def get_prompt(prompt_key: str) -> str:
    """
    Retrieve a system prompt from Bedrock by key (prompt name), using ARN from DynamoDB if table provided.

    Args:
        prompt_key (str): The name of the prompt in Bedrock.
        dynamodb_table_name (str, optional): The name of the DynamoDB table storing prompt ARNs.

    Returns:
        str: The corresponding prompt string.

    Raises:
        ClientError: If the prompt retrieval fails (e.g., access issues).
        KeyError: If the prompt_key is not found in DynamoDB (if table provided) or in Bedrock.
        ValueError: If DynamoDB table is provided but ARN retrieval fails unexpectedly.
    """
    bedrock_client = boto3.client('bedrock-agent')  # Assuming this is how the client is created; adjust if needed

    if dynamodb_table_name:
        dynamodb = boto3.resource('dynamodb')
        table = dynamodb.Table(dynamodb_table_name)
        response = table.get_item(Key={'prompt_name': prompt_key})
        if 'Item' not in response:
            raise KeyError(f"Prompt '{prompt_key}' not found in DynamoDB table '{dynamodb_table_name}'.")
        prompt_identifier = response['Item']['arn']
        print(f"Retrieved ARN '{prompt_identifier}' for prompt '{prompt_key}' from DynamoDB.")
    else:
        prompt_identifier = prompt_key  # Fallback to using name if no DynamoDB table provided

    try:
        response = bedrock_client.get_prompt(promptIdentifier=prompt_identifier)
        # Extract text from the first variant
        variants = response.get('variants', [])
        if not variants:
            raise ValueError("No variants found in the prompt response.")
        variant = variants[0]
        template_config = variant.get('templateConfiguration', {})
        if 'text' not in template_config:
            raise ValueError("No text template configuration found in the variant.")
        prompt_text = template_config['text'].get('text')
        if not prompt_text:
            raise ValueError("Prompt text is empty or not found in the template configuration.")
        return prompt_text
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            raise KeyError(f"Prompt '{prompt_key}' not found in Bedrock (using identifier '{prompt_identifier}').") from e
        else:
            raise e