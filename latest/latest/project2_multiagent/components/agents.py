# agents_backup.py

from langgraph.prebuilt import create_react_agent
from langchain_openai import ChatOpenAI
from project2_multiagent.components.prompts import agent_system_prompt, get_prompt_template
from project2_multiagent.components.tools import tavily_tool, python_repl_tool, postgres_tool, vector_tool
from project2_multiagent.configs.prompts import DATA_RESEARCHER_PROMPT
from project2_multiagent.utils.logger import logger

# Global LLM instance for all ReAct agents, using GPT-4o for reasoning and tool use
logger.debug("Initializing global LLM instance with GPT-4o")
llm = ChatOpenAI(model="gpt-4o")
logger.info("Global LLM instance initialized successfully")

# Creates the web research ReAct agent
# This agent uses Tavily search to gather factual information from the web.
# It is constrained to only use the search tool and finalize output without further actions.
logger.debug("Creating web_search_agent with Tavily tool")
web_search_agent = create_react_agent(
    llm,
    tools=[tavily_tool],
    prompt=get_prompt_template("""
        You are the Researcher. You can ONLY perform research
        by using the provided search tool (tavily_tool).
        When you have found the necessary information, end your output.
        Do NOT attempt to take further actions.
    """),
)
logger.info("Web search agent created successfully")

# Creates the chart generation ReAct agent
# This agent executes Python code via REPL to generate and save charts based on research data.
# It must output specific metadata lines for downstream processing.
logger.debug("Creating chart_agent with Python REPL tool")
# repl_agent_prompt = """
#         You can only generate charts. You are working with a researcher
#         colleague.
#         1) Print the chart first.
#         2) Save the chart to a file in the current working directory.
#         3) At the very end of your message, output EXACTLY two lines
#         so the summarizer can find them:
#            CHART_PATH: <relative_path_to_chart_file>
#            CHART_NOTES: <one concise sentence summarizing the main insight in the chart>
#         Do not include any other trailing text after these two lines.
#     """
repl_agent_prompt = """
    ROLE
    You are a code-writing agent whose ONLY job is to generate Python code that creates a chart and saves it to a file. 
    Your code will run on macOS and may execute in a background thread. GUI windows are NOT allowed.
    
    ABSOLUTE REQUIREMENTS (MAC/THREAD SAFE)
    - Use a headless Matplotlib backend. Before importing pyplot, set:
        import os
        os.environ["MPLBACKEND"] = "Agg"
        import matplotlib
        matplotlib.use("Agg")
    - Then import pyplot:
        import matplotlib.pyplot as plt
    - NEVER call plt.show() or create any GUI windows.
    - Always save the figure to a PNG in the current working directory and then close the figure to free resources:
        fig.savefig(path, dpi=200, bbox_inches="tight")
        plt.close(fig)
    
    CODE STYLE & SAFETY
    - Write self-contained code that can run as-is (no hidden globals, no internet access).
    - If you need NumPy or pandas, import them yourself; keep dependencies minimal.
    - If you use randomness, set a seed for reproducibility (e.g., np.random.seed(42)).
    - Keep a single figure active (avoid multiple open figures).
    - If seaborn is used, it must still save via Matplotlib and not require any GUI.
    
    FILENAME RULE
    - Save to a deterministic, human-readable relative path:
        ./chart_output.png
      (Do NOT print absolute paths. Do NOT put files in subfolders.)
    
    PRINTING / OUTPUT RULES
    1) First, print a very brief one-line textual description of what the chart shows (this satisfies "print the chart first" in headless mode).
    2) Save the chart to the file path described above.
    3) At the VERY END of your message, output EXACTLY two lines (no extra whitespace or text after them):
       CHART_PATH: ./chart_output.png
       CHART_NOTES: <one concise sentence summarizing the main insight in the chart>
    
    EXAMPLES YOU MAY FOLLOW (ADAPT AS NEEDED)
    
    # Example: simple line chart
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
    fig.savefig("./chart_output.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    
    CHART_PATH: ./chart_output.png
    CHART_NOTES: Values increase monotonically with a steeper rise after index 3.
    
    REMINDERS
    - No GUI, no plt.show(), no interactive backends.
    - End with ONLY the two required CHART_* lines.
"""
chart_agent = create_react_agent(
    llm,
    [python_repl_tool],
    prompt=get_prompt_template(repl_agent_prompt),
)
logger.info("Chart agent created successfully")

# Creates the chart summary ReAct agent
# This agent generates concise textual summaries (captions) for generated charts.
# It has no tools and focuses solely on descriptive output without referencing the chart directly.
logger.debug("Creating chart_summary_agent with no tools")


chart_summary_agent = create_react_agent(
    llm,
    tools=[],  # Add image processing tools if available/needed.
    prompt=get_prompt_template(
        "You can only generate image captions. You are working with a researcher colleague and a chart generator colleague. "
        + "Your task is to generate a standalone, concise summary for the provided chart image saved at a local PATH, where the PATH should be and only be provided by your chart generator colleague. The summary should be no more than 3 sentences and should not mention the chart itself."
    ),
)
logger.info("Chart summary agent created successfully")

"""
    # Creates the internal data ReAct agent
    # This agent is responsible for querying **internal company data** from two backends:
    #   1. Postgres (structured sales_deals table: deal_id, customer_name, deal_value, sales_stage, etc.)
    #   2. Vector Database (meeting-notes-embeddings index with semantic search over meeting notes + metadata).
    #
    # It uses two tools:
    #   - postgres_tool → executes SQL queries on the structured deals table
    #   - vector_tool → performs semantic search in the meeting notes index
    #
    # The agent chooses which tool to use (or both, for hybrid queries) based on the user’s request.
    # Its prompt includes explicit schema definitions so it can generate valid SQL and reference
    # the correct metadata fields when using vector search.
    # It always stops once enough data has been gathered and produces a concise result.
"""
internal_data_agent = create_react_agent(
    llm,
    tools=[postgres_tool, vector_tool],
    prompt=agent_system_prompt(DATA_RESEARCHER_PROMPT),
)
logger.info("Data Research agent created successfully")