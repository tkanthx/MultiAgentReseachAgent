# state.py
from typing import TypedDict, Annotated, Any
from langchain_core.messages import BaseMessage
import operator


class State(TypedDict):
    """
    Represents the shared state across the multi-agent workflow.

    This TypedDict defines the structure of the state that is passed between nodes
    in the LangGraph workflow. It includes messages for conversation history,
    planning information, execution tracking, and the final answer.
    """
    messages: Annotated[list[BaseMessage], operator.add]  # Cumulative list of messages from all agents
    plan: dict[str, Any]  # The current execution plan as a dictionary of steps
    current_step: int  # The current step index in the plan being executed
    replan_flag: bool  # Flag indicating if a replan is triggered for the current step
    replan_attempts: dict[int, int]  # Tracks the number of replan attempts per step to prevent infinite loops
    last_reason: str  # The reason provided by the executor for the last decision
    agent_query: str  # The query or instruction passed to the current agent
    user_query: str  # The original user query for reference
    enabled_agents: list[str]  # List of available agents that can be invoked
    final_answer: str  # The synthesized final response to the user