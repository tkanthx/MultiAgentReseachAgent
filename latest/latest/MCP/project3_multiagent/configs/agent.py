import os

agent_config = {
        "web_researcher": {
            "name": "Web Researcher",
            "capability": "Fetch public data via Tavily web search",
            "use_when": "Public information, news, current events, or external facts are needed",
            "limitations": "Cannot access private/internal company data",
            "output_format": "Raw research data and findings from public sources",
        },
        "data_researcher": {
            "name": "Data Researcher",
            "capability": (
                "Query internal company data across two sources:\n"
                "1. Postgres (structured deals: company name, deal value, sales rep, close date, deal status, product line)\n"
                "2. Vector Database (unstructured meeting notes: customer concerns, budget, features, initiatives, themes)"
            ),
            "use_when": (
                "User asks about internal/company data, structured deal analytics, or thematic/qualitative insights "
                "from meeting notes."
            ),
            "limitations": (
                "Does not fetch real-time public web data. Requires SQL for Postgres queries and similarity search "
                "for Vector DB queries."
            ),
            "output_format": (
                "For structured requests: return JSON/SQL results with the exact fields. "
                "For unstructured requests: return concise relevant excerpts with metadata. "
                "For hybrid queries: merge results from both Postgres and Vector DB."
            ),
        },
        "chart_generator": {
            "name": "Chart Generator",
            "capability": "Build visualizations from structured data",
            "use_when": "User explicitly requests charts, graphs, plots, visualizations (keywords: chart, graph, plot, visualise, bar-chart, line-chart, histogram, etc.)",
            "limitations": "Requires structured data input from previous steps",
            "output_format": "Visual charts and graphs",
            "position_requirement": "Must be used as final step after data gathering is complete",
        },
        "chart_summarizer": {
            "name": "Chart Summarizer",
            "capability": "Summarize and explain chart visualizations",
            "use_when": "After chart_generator has created a visualization",
            "limitations": "Requires a chart as input",
            "output_format": "Written summary and analysis of chart content",
        },
        "synthesizer": {
            "name": "Synthesizer",
            "capability": "Write comprehensive prose summaries of findings",
            "use_when": "Final step when no visualization is requested - combines all previous research",
            "limitations": "Requires research data from previous steps",
            "output_format": "Coherent written summary incorporating all findings",
            "position_requirement": "Should be used as final step when no chart is needed",
        },
    }

MAX_REPLANS = 3

base_line_agents =  ["web_researcher", "data_researcher","chart_generator", "chart_summarizer", "synthesizer"]

# Define AWS-related constants with defaults
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
AWS_BEDROCK_SERVICE_NAME = "bedrock-agentcore"

# Gateway URL for MCP (Managed Control Plane) with fallback
GATEWAY_URL = os.getenv(
    "MCP_GATEWAY_URL",
    "https://research-assistant-mcp-noeiqjupep.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp",
)