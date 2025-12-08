# import asyncio
# import hashlib
# import json
# import logging
# import os
# from typing import Any, Dict, List, Optional, Tuple
# from urllib.parse import urlparse
#
# import boto3
# from botocore.auth import SigV4Auth
# from botocore.awsrequest import AWSRequest
# from dotenv import load_dotenv
# import httpx
# from langchain_tavily import TavilySearch
# from pydantic import BaseModel, create_model, Field
# from langchain_openai import ChatOpenAI
# from langchain_core.tools import StructuredTool
# from langgraph.prebuilt import create_react_agent
#
# from components.prompts import agent_system_prompt
# from configs.prompts import DATA_RESEARCHER_PROMPT
#
# # -----------------------------------------------------------------------------
# # Logging / env
# # -----------------------------------------------------------------------------
# logger = logging.getLogger(__name__)
# logger.setLevel(logging.DEBUG)
# load_dotenv()
#
# # LLM + Agent
# llm = ChatOpenAI(model="gpt-4o")
# tavily_tool = TavilySearch(max_results=5)
#
# AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
# AWS_SERVICE = "bedrock-agentcore"
# GATEWAY_URL = os.getenv(
#     "MCP_GATEWAY_URL",
#     "https://research-assistant-mcp-06vzgtflmp.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp",
# )
# GATEWAY_HOST = (urlparse(GATEWAY_URL).hostname or "").lower()
#
# # -----------------------------------------------------------------------------
# # Local prompts (you can swap to prompts/get later)
# # -----------------------------------------------------------------------------
# def get_prompt(prompt_key: str) -> str:
#     REPL_AGENT_PROMPT = """
#     ROLE
#     You are a code-writing agent whose ONLY job is to generate Python code that creates a chart and saves it to a file.
#     Your code will run in a headless Linux (Lambda) environment. GUI windows are NOT allowed.
#
#     ABSOLUTE REQUIREMENTS (LAMBDA/HEADLESS SAFE)
#     - Use a headless Matplotlib backend. Before importing pyplot, set:
#         import os
#         os.environ["MPLBACKEND"] = "Agg"
#         import matplotlib
#         matplotlib.use("Agg")
#     - Then import pyplot:
#         import matplotlib.pyplot as plt
#     - NEVER call plt.show() or create any GUI windows.
#     - Always save the figure to a PNG file in the /tmp directory (Lambda local storage) and then close the figure to free resources:
#         fig.savefig("/tmp/chart_output.png", dpi=200, bbox_inches="tight")
#         plt.close(fig)
#
#     CODE STYLE & SAFETY
#     - Write self-contained code that can run as-is (no hidden globals, no internet access).
#     - If you need NumPy or pandas, import them yourself; keep dependencies minimal.
#     - If you use randomness, set a seed for reproducibility (e.g., np.random.seed(42)).
#     - Keep a single figure active (avoid multiple open figures).
#     - If seaborn is used, it must still save via Matplotlib and not require any GUI.
#
#     FILENAME RULE
#     - Save ONLY to:
#         /tmp/chart_output.png
#       (Do NOT use absolute home paths, do NOT create subfolders, and do NOT print raw base64.)
#
#     PRINTING / OUTPUT RULES
#     1) First, print a very brief one-line textual description of what the chart shows (this satisfies "print the chart first" in headless mode).
#     2) Save the chart to /tmp/chart_output.png.
#     3) At the VERY END of your output, print EXACTLY two lines (no extra whitespace or text after them):
#        CHART_PATH: /tmp/chart_output.png
#        CHART_NOTES: <one concise sentence summarizing the main insight in the chart>
#
#     EXAMPLE YOU MAY FOLLOW (ADAPT AS NEEDED)
#     --------------------------------------------------
#     import os
#     os.environ["MPLBACKEND"] = "Agg"
#     import matplotlib
#     matplotlib.use("Agg")
#     import matplotlib.pyplot as plt
#
#     xs = list(range(1, 6))
#     ys = [2, 3, 5, 7, 11]
#
#     print("Line chart of values across 5 categories.")
#     fig, ax = plt.subplots()
#     ax.plot(xs, ys, marker="o")
#     ax.set_xlabel("Index")
#     ax.set_ylabel("Value")
#     ax.set_title("Sample Line Chart")
#     fig.tight_layout()
#     fig.savefig("/tmp/chart_output.png", dpi=200, bbox_inches="tight")
#     plt.close(fig)
#
#     CHART_PATH: /tmp/chart_output.png
#     CHART_NOTES: Values increase steadily with a sharper rise after index 3.
#     --------------------------------------------------
#
#     REMINDERS
#     - No GUI, no plt.show(), no interactive backends.
#     - End with ONLY the two required CHART_* lines.
#     - Use /tmp as the only writable directory.
#     """
#     return {
#         "web_researcher": """You are the Researcher. You can ONLY perform research
#         by using the provided search tool (tavily_tool).
#         When you have found the necessary information, end your output.
#         Do NOT attempt to take further actions.""",
#         "chart_prompt": REPL_AGENT_PROMPT,
#         "chart_summary_prompt": """
# You can only generate image captions. You are working with a researcher colleague and a chart generator colleague.
# Your task is to generate a standalone, concise summary for the provided chart image saved at a local PATH, where the PATH should be and only be provided by your chart generator colleague. The summary should be no more than 3 sentences and should not mention the chart itself.
# """,
#         "data_researcher_prompt": DATA_RESEARCHER_PROMPT,
#     }[prompt_key]
#
# # -----------------------------------------------------------------------------
# # SigV4 exact-bytes POST
# # -----------------------------------------------------------------------------
# def _sigv4_headers(method: str, url: str, headers: Dict[str, str], body: bytes) -> Dict[str, str]:
#     session = boto3.Session()
#     creds = session.get_credentials().get_frozen_credentials()
#     region = session.region_name or AWS_REGION
#
#     hdrs = dict(headers or {})
#     hdrs.setdefault("Content-Type", "application/json")
#     hdrs["X-Amz-Content-Sha256"] = hashlib.sha256(body or b"").hexdigest()
#
#     aws_req = AWSRequest(method=method, url=url, data=body, headers=hdrs)
#     SigV4Auth(creds, AWS_SERVICE, region).add_auth(aws_req)
#     return dict(aws_req.headers)
#
# async def _post_json_signed(url: str, payload: Dict[str, Any]) -> httpx.Response:
#     body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
#     headers = _sigv4_headers("POST", url, {"Accept": "application/json"}, body)
#     async with httpx.AsyncClient(timeout=30.0) as client:
#         return await client.post(url, content=body, headers=headers)
#
# # -----------------------------------------------------------------------------
# # Minimal MCP JSON-RPC client (no handshake)
# # -----------------------------------------------------------------------------
# class GatewayMCPClient:
#     def __init__(self, url: str):
#         self.url = url
#
#     async def _rpc(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
#         req = {"jsonrpc": "2.0", "id": method, "method": method}
#         if params:
#             req["params"] = params
#         resp = await _post_json_signed(self.url, req)
#         if resp.status_code != 200:
#             raise RuntimeError(f"MCP HTTP {resp.status_code}: {resp.text}")
#         data = resp.json()
#         if "error" in data:
#             raise RuntimeError(f"MCP {method} error: {data['error']}")
#         return data.get("result", {})
#
#     async def list_tools(self) -> List[Dict[str, Any]]:
#         res = await self._rpc("tools/list")
#         return res.get("tools", [])
#
#     async def get_prompt(self, name: str, server: str = "main") -> List[Dict[str, Any]]:
#         # If you later store prompts in Gateway, use this:
#         # res = await self._rpc("prompts/get", {"name": name, "server": server})
#         # return res.get("messages", [])
#         return [{"role": "system", "content": get_prompt(name)}]
#
#     async def call_tool(self, full_tool_name: str, arguments: Dict[str, Any]) -> Any:
#         res = await self._rpc("tools/call", {"name": full_tool_name, "arguments": arguments})
#         return res
#
# # -----------------------------------------------------------------------------
# # JSON Schema -> Pydantic model
# # -----------------------------------------------------------------------------
# def _jsonschema_to_model(schema: Dict[str, Any]) -> BaseModel:
#     if (schema or {}).get("type") != "object":
#         # fallback single string arg
#         class Args(BaseModel):
#             payload: str = Field(..., description="JSON string payload for the tool")
#         return Args
#
#     props = schema.get("properties", {})
#     required = set(schema.get("required", []))
#     fields: Dict[str, Tuple[Any, Any]] = {}
#
#     for name, s in props.items():
#         typ = s.get("type", "string")
#         desc = s.get("description", None)
#         py_t = str
#         if typ in ("number", "integer"):
#             py_t = float
#         elif typ == "boolean":
#             py_t = bool
#         elif typ == "array":
#             py_t = List[Any]
#         elif typ == "object":
#             py_t = Dict[str, Any]
#
#         if name in required:
#             fields[name] = (py_t, Field(..., description=desc))
#         else:
#             fields[name] = (Optional[py_t], Field(None, description=desc))
#
#     return create_model("Args", **fields)  # type: ignore
#
# def _normalize(name: str) -> str:
#     return name.split("___", 1)[1] if "___" in name else name
#
# # -----------------------------------------------------------------------------
# # Build LC tools from Gateway tools
# # -----------------------------------------------------------------------------
# def build_lc_tools(gw_tools: List[Dict[str, Any]], gw_client: GatewayMCPClient) -> List[StructuredTool]:
#     tools: List[StructuredTool] = []
#
#     for t in gw_tools:
#         full_name = t["name"]  # e.g., tool-postgres___postgres_tool
#         user_name = _normalize(full_name)  # e.g., postgres_tool
#         desc = t.get("description") or f"MCP tool {user_name}"
#         args_model = _jsonschema_to_model(t.get("inputSchema", {}))
#
#         async def _runner(_full=full_name, **kwargs):
#             # If fallback Args used, translate 'payload'
#             if "payload" in kwargs and len(kwargs) == 1:
#                 try:
#                     kwargs = json.loads(kwargs["payload"])
#                 except Exception:
#                     kwargs = {"payload": kwargs["payload"]}
#             result = await gw_client.call_tool(_full, kwargs)
#             # Flatten typical MCP content format
#             content = result.get("content", [])
#             if isinstance(content, list):
#                 return "\n".join([c.get("text", str(c)) for c in content])
#             return str(content)
#
#         tools.append(
#             StructuredTool.from_function(
#                 coroutine=_runner,  # async function
#                 name=user_name,
#                 description=desc,
#                 args_schema=args_model,
#             )
#         )
#
#     return tools
#
# # -----------------------------------------------------------------------------
# # Build a ReAct agent from Gateway
# # -----------------------------------------------------------------------------
# async def build_agent_from_gateway(
#     gateway_url: str,
#     prompt_name: str,
#     include_tools: Optional[List[str]] = None,
# ):
#     gw = GatewayMCPClient(gateway_url)
#
#     # Tools
#     all_tools = await gw.list_tools()
#     logger.debug("Gateway tools: %s", [t["name"] for t in all_tools])
#
#     # Filter by normalized names (e.g., "postgres_tool")
#     if include_tools:
#         want = set(include_tools)
#         all_tools = [t for t in all_tools if _normalize(t["name"]) in want]
#         logger.debug("Filtered tools: %s", [t["name"] for t in all_tools])
#
#     lc_tools = build_lc_tools(all_tools, gw)
#
#     # Prompt (using local for now)
#     msgs = await gw.get_prompt(prompt_name)
#     prompt_text_parts = []
#     for m in msgs:
#         c = m.get("content")
#         if isinstance(c, str):
#             prompt_text_parts.append(c)
#         elif isinstance(c, dict) and "text" in c:
#             prompt_text_parts.append(c["text"])
#     system_prompt = "\n".join(prompt_text_parts)
#
#
#     agent = create_react_agent(llm, tools=lc_tools, prompt=system_prompt)
#     return agent
#
# def build_sync_agent(prompt_name: str, include_tools: Optional[List[str]] = None):
#     return asyncio.run(build_agent_from_gateway(GATEWAY_URL, prompt_name, include_tools))
#
# # -----------------------------------------------------------------------------
# # Build your agents (use the tools you actually have)
# # -----------------------------------------------------------------------------
# logger.debug("Building agents...")
#
# web_search_agent  = build_sync_agent("web_researcher", ["tavily-mcp-server___tavily_search"])
# chart_agent       = build_sync_agent("chart_prompt", ["python_repl_tool"])
# chart_summary_agent = build_sync_agent("chart_summary_prompt", [])                   # no tools needed
# internal_data_agent = build_sync_agent("data_researcher_prompt", ["postgres_tool", "vector_tool"])
# logger.info("All agents built successfully.")


# main.py
# This is the entry point module that builds and initializes all agents.
# It imports from other modules and logs the process.

from langchain_tavily import TavilySearch  # For tavily tool (if used directly)
from MCP.project3_multiagent.components.agent_builder import build_sync_agent  # Import agent builder
from MCP.project3_multiagent.components.prompts import agent_system_prompt  # Assuming this exists
from MCP.project3_multiagent.mcp.prompts import DATA_RESEARCHER_PROMPT  # Import from mcp.prompts
from MCP.project3_multiagent.utils.logger import logger

# Initialize Tavily tool (if needed directly; otherwise, used via gateway)
tavily_tool = TavilySearch(max_results=5)

# Build agents
logger.debug("Building agents...")

web_search_agent = build_sync_agent("web_researcher", ["tavily-mcp-server___tavily_search"])
chart_agent = build_sync_agent("chart_prompt", ["python_repl_tool"])
chart_summary_agent = build_sync_agent("chart_summary_prompt", [])  # No tools needed
internal_data_agent = build_sync_agent("data_researcher_prompt", ["postgres_tool", "vector_tool"])

logger.info("All agents built successfully.")