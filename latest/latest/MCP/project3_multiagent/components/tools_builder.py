# tools_builder.py
# This module handles conversion of JSON schemas to Pydantic models
# and building LangChain tools from gateway tools.
import json
from typing import Any, Dict, List, Optional, Tuple  # Import typing for type hints on variables and function signatures
from pydantic import BaseModel, create_model, \
    Field  # Import Pydantic components for dynamic model creation and field definitions
from langchain_core.tools import StructuredTool  # Import StructuredTool from LangChain for creating tool wrappers

from MCP.project3_multiagent.components.mcp_client import GatewayMCPClient


# Import MCP client class for interacting with the gateway


def _jsonschema_to_model(schema: Dict[str, Any]) -> BaseModel:
    """
    Convert a JSON schema to a Pydantic model for tool arguments.

    Args:
        schema (Dict[str, Any]): JSON schema.

    Returns:
        BaseModel: Pydantic model for arguments.
    """
    # Check if the schema is not an object type; if so, use a fallback model with a single string payload
    if (schema or {}).get("type") != "object":
        # Define a fallback Args model with a required 'payload' field for generic JSON string input
        class Args(BaseModel):
            payload: str = Field(..., description="JSON string payload for the tool")

        return Args

    # Extract properties from the schema, defaulting to an empty dict if not present
    props = schema.get("properties", {})

    # Get the list of required fields as a set for efficient lookups
    required = set(schema.get("required", []))

    # Initialize an empty dictionary to hold field definitions for the Pydantic model
    fields: Dict[str, Tuple[Any, Any]] = {}

    # Iterate over each property in the schema
    for name, s in props.items():
        # Determine the type from the schema, defaulting to 'string' if not specified
        typ = s.get("type", "string")

        # Extract the description from the schema property, if available
        desc = s.get("description", None)

        # Set the Python type based on the JSON schema type
        py_t = str  # Default to string
        if typ in ("number", "integer"):
            py_t = float  # Use float for numbers to handle both int and float
        elif typ == "boolean":
            py_t = bool  # Direct mapping to bool
        elif typ == "array":
            py_t = List[Any]  # Use List[Any] for arrays of any type
        elif typ == "object":
            py_t = Dict[str, Any]  # Use Dict[str, Any] for nested objects

        # If the field is required, use Field with ellipsis (...) to mark it as mandatory
        if name in required:
            fields[name] = (py_t, Field(..., description=desc))
        else:
            # For optional fields, set default to None
            fields[name] = (Optional[py_t], Field(None, description=desc))

    # Dynamically create and return a Pydantic model named 'Args' with the defined fields
    return create_model("Args", **fields)  # type: ignore


def _normalize(name: str) -> str:
    """
    Normalize tool name by removing prefix if present.

    Args:
        name (str): Full tool name.

    Returns:
        str: Normalized name.
    """
    # Split the name by '___' and return the second part if present; otherwise, return the original name
    return name.split("___", 1)[1] if "___" in name else name


def build_lc_tools(gw_tools: List[Dict[str, Any]], gw_client: GatewayMCPClient) -> List[StructuredTool]:
    """
    Build LangChain StructuredTools from gateway tools.

    Args:
        gw_tools (List[Dict[str, Any]]): List of gateway tool dictionaries.
        gw_client (GatewayMCPClient): MCP client instance.

    Returns:
        List[StructuredTool]: List of LangChain tools.
    """
    # Initialize an empty list to hold the created StructuredTools
    tools: List[StructuredTool] = []

    # Iterate over each tool dictionary from the gateway
    for t in gw_tools:
        # Extract the full tool name (e.g., 'tool-postgres___postgres_tool')
        full_name = t["name"]

        # Normalize the user-facing name by removing the prefix
        user_name = _normalize(full_name)  # e.g., 'postgres_tool'

        # Get the tool description, falling back to a default if not provided
        desc = t.get("description") or f"MCP tool {user_name}"

        # Convert the input schema to a Pydantic model for argument validation
        args_model = _jsonschema_to_model(t.get("inputSchema", {}))

        # Define an async runner function for the tool, capturing full_name in closure
        async def _runner(_full=full_name, **kwargs):
            # Handle fallback case where the only argument is 'payload' (JSON string)
            if "payload" in kwargs and len(kwargs) == 1:
                try:
                    # Attempt to parse the payload as JSON
                    kwargs = json.loads(kwargs["payload"])
                except Exception:
                    # If parsing fails, wrap the original payload in a dict
                    kwargs = {"payload": kwargs["payload"]}

            # Call the tool via the gateway client and await the result
            result = await gw_client.call_tool(_full, kwargs)

            # Extract content from the result, defaulting to an empty list
            content = ""

            # If content is a list, join text elements into a single string
            if isinstance(content, list):
                return str(result)
            if isinstance(content, dict):
                return json.dumps(result)
            else:
                return str(result)

        # Append a new StructuredTool created from the async runner
        tools.append(
            StructuredTool.from_function(
                coroutine=_runner,  # async function
                name=user_name,  # User-facing name
                description=desc,  # Tool description
                args_schema=args_model,  # Pydantic schema for args
            )
        )

    # Return the list of built tools
    return tools