import asyncio
import json
import traceback
import uuid
from datetime import datetime
from typing import Dict, List, Optional, TypedDict, Annotated, Literal
from operator import add
from langgraph.graph import StateGraph, END, START, MessagesState
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import uvicorn
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Define tools
@tool
def search_knowledge_base(query: str) -> str:
    """
    Search the company knowledge base for relevant information based on the provided query.

    This tool scans a predefined dictionary of common customer support topics and returns
    the most relevant entry if a matching keyword is found in the query. The search is
    case-insensitive and looks for exact substring matches in predefined keys.

    Args:
        query (str): The customer's query string to search against the knowledge base.

    Returns:
        str: A formatted string containing the relevant knowledge base information prefixed
             with "Knowledge Base Result:", or a message indicating no relevant information
             was found.

    Examples:
        >>> search_knowledge_base("How do I get a refund?")
        'Knowledge Base Result: Refunds can be processed within 30 days. Please provide order number.'

    Note:
        The knowledge base is static and hardcoded. In a production environment, this should
        be replaced with a dynamic search against a database or vector store.
    """
    knowledge = {
        "refund": "Refunds can be processed within 30 days. Please provide order number.",
        "shipping": "Standard shipping takes 3-5 business days. Express takes 1-2 days.",
        "returns": "Returns are accepted within 30 days in original condition.",
        "account": "Account issues can be resolved by resetting password or contacting support.",
        "payment": "We accept credit cards, PayPal, and bank transfers.",
        "warranty": "Products have 1-year warranty covering manufacturing defects."
    }
    for key, value in knowledge.items():
        if key.lower() in query.lower():
            return f"Knowledge Base Result: {value}"
    return "No relevant information found in knowledge base."


@tool
def check_order_status(order_id: str) -> str:
    """
    Check the status of a customer order by order ID without assuming existence.

    This tool queries a predefined mock database of orders and returns the current status
    if the order ID is found. It handles uppercase normalization for the ID and provides
    a clear error message if the order is not found, prompting verification.

    Args:
        order_id (str): The unique order identifier (e.g., 'ORD001') to check.

    Returns:
        str: A formatted status message prefixed with "Order Status:" if found, or an error
             message indicating the order was not found.

    Examples:
        >>> check_order_status("ORD001")
        'Order Status: Order shipped on 2024-01-15. Tracking: TRK123456. Expected delivery: 2024-01-18.'
        >>> check_order_status("INVALID")
        'Order INVALID not found. Please verify the order number.'

    Note:
        The orders database is static and for demonstration. In production, integrate with
        a real order management system (e.g., via API or database query).
    """
    orders = {
        "ORD001": "Order shipped on 2024-01-15. Tracking: TRK123456. Expected delivery: 2024-01-18.",
        "ORD002": "Order processing. Payment confirmed. Will ship within 24 hours.",
        "ORD003": "Order delivered on 2024-01-10. Customer signature received.",
        "ORD004": "Order cancelled at customer request. Refund processed."
    }
    if order_id.upper() in orders:
        return f"Order Status: {orders[order_id.upper()]}"
    return f"Order {order_id} not found. Please verify the order number."


@tool
def escalate_to_human(reason: str, customer_info: str) -> str:
    """
    Escalate the conversation to a human agent with a reason and customer details.

    This tool generates a unique escalation ticket ID and formats a confirmation message
    including the reason for escalation and customer information. It is used when the AI
    cannot resolve the issue autonomously.

    Args:
        reason (str): A brief explanation of why escalation is needed (e.g., "Complex technical issue").
        customer_info (str): Relevant customer details (e.g., "Email: user@example.com, Order: ORD001").

    Returns:
        str: A formatted escalation confirmation message including a unique ticket ID.

    Examples:
        >>> escalate_to_human("Billing dispute unresolved", "John Doe, john@example.com")
        'Escalated to human agent. Ticket ID: ESC_A1B2C3D4. Reason: Billing dispute unresolved. Customer: John Doe, john@example.com'

    Note:
        The ticket ID is generated using UUID for uniqueness. In production, integrate with
        a ticketing system like Zendesk or Jira to create real tickets.
    """
    escalation_id = f"ESC_{uuid.uuid4().hex[:8].upper()}"
    return f"Escalated to human agent. Ticket ID: {escalation_id}. Reason: {reason}. Customer: {customer_info}"


@tool
def create_support_ticket(issue: str, priority: Literal["low", "medium", "high"] = "medium") -> str:
    """
    Create a support ticket for a customer issue with specified priority.

    This tool generates a unique ticket ID and formats a creation confirmation message
    including the issue description and priority level. It is suitable for issues that
    require follow-up but not immediate human escalation.

    Args:
        issue (str): A description of the customer's issue (e.g., "Unable to reset password").
        priority (Literal["low", "medium", "high"], optional): The urgency level of the ticket.
            Defaults to "medium". Options: "low", "medium", "high".

    Returns:
        str: A formatted ticket creation message including a unique ticket ID and expected response time.

    Examples:
        >>> create_support_ticket("Shipping delay inquiry", "high")
        'Support ticket created: TKT_E5F6G7H8. Issue: Shipping delay inquiry. Priority: high. Expected response: 24-48 hours.'

    Note:
        Expected response time is hardcoded. In production, this should query SLA based on priority
        and integrate with a ticketing system.
    """
    ticket_id = f"TKT_{uuid.uuid4().hex[:8].upper()}"
    return f"Support ticket created: {ticket_id}. Issue: {issue}. Priority: {priority}. Expected response: 24-48 hours."


# Define state schema
class CustomerSupportState(MessagesState):
    """
    Custom state schema extending MessagesState for the customer support workflow.

    This class maintains the conversation history (messages) while adding support-specific
    fields for tracking query details, tool usage, escalation status, resolution confidence,
    and workflow steps.

    Attributes:
        customer_query (str): The initial customer query string.
        tools_used (Annotated[List[str], add]): A cumulative list of tools invoked during the conversation.
        escalation_needed (bool): Flag indicating if human escalation is required.
        issue_resolved (bool): Flag indicating if the issue has been fully resolved.
        confidence_score (float): A score (0.0-1.0) representing the agent's confidence in resolution.
        current_step (str): The current node/step in the workflow graph.
    """
    customer_query: str
    tools_used: Annotated[List[str], add]
    escalation_needed: bool
    issue_resolved: bool
    confidence_score: float
    current_step: str


def serialize_message(message: BaseMessage) -> Dict:
    """
    Convert a BaseMessage to a JSON-serializable dictionary.

    This utility function handles serialization of LangChain messages, including special
    handling for AIMessage tool calls and ToolMessage IDs, to ensure compatibility with
    JSON streaming over HTTP.

    Args:
        message (BaseMessage): The LangChain message object to serialize.

    Returns:
        Dict: A dictionary representation of the message with type, content, ID, and additional
              fields for tool calls or tool message IDs.

    Raises:
        None: Handles missing attributes gracefully with getattr defaults.
    """
    serialized = {
        "type": type(message).__name__,
        "content": message.content,
        "id": getattr(message, 'id', None),
        "additional_kwargs": getattr(message, 'additional_kwargs', {})
    }
    if isinstance(message, AIMessage) and hasattr(message, 'tool_calls') and message.tool_calls:
        serialized["tool_calls"] = [
            {"name": call.get("name"), "args": call.get("args"), "id": call.get("id")}
            for call in message.tool_calls
        ]
    elif isinstance(message, ToolMessage):
        serialized["tool_call_id"] = getattr(message, 'tool_call_id', None)
    return serialized


def serialize_state(state: Dict) -> Dict:
    """
    Convert state to a JSON-serializable dictionary.

    This function extracts and serializes the workflow state, focusing on messages and
    custom fields, to prepare for streaming or API responses. It aggregates messages from
    nested structures if present.

    Args:
        state (Dict): The current workflow state dictionary.

    Returns:
        Dict: A serialized state dictionary with messages list and custom fields.

    Note:
        Assumes messages may be nested under a "messages" key in the state dict.
    """
    serialized_state = {
        "messages": [],
        "customer_query": state.get("customer_query", ""),
        "tools_used": state.get("tools_used", []),
        "escalation_needed": state.get("escalation_needed", False),
        "issue_resolved": state.get("issue_resolved", False),
        "confidence_score": state.get("confidence_score", 0.0),
        "current_step": state.get("current_step", "")
    }
    messages = []
    for key, value in state.items():
        if isinstance(value, dict) and "messages" in value:
            messages.extend(value["messages"])
    serialized_state["messages"] = [serialize_message(msg) for msg in messages]
    return serialized_state


# Create LLM with tools
def create_llm_with_tools():
    """
    Create and configure an LLM instance bound to the customer support tools.

    This factory function initializes a ChatOpenAI model with GPT-4 and binds it to the
    predefined tools for dynamic invocation during agent reasoning.

    Returns:
        tuple: A tuple containing the bound LLM instance and the list of tools.

    Note:
        Temperature is set to 0 for deterministic responses. Model can be swapped via the
        ChatOpenAI constructor.
    """
    llm = ChatOpenAI(model="gpt-4", temperature=0)
    tools = [search_knowledge_base, check_order_status, escalate_to_human, create_support_ticket]
    return llm.bind_tools(tools), tools


# Agent node
async def customer_service_agent(state: CustomerSupportState):
    """
    LangGraph node for the customer service agent reasoning step.

    This async function invokes the bound LLM with the conversation history and a system
    prompt, generating the next AI response. It handles prefixes for final messages or
    human-in-the-loop requests based on the system instructions.

    Args:
        state (CustomerSupportState): The current workflow state.

    Returns:
        Dict: An update dictionary containing the new AI message to append to the state.

    Note:
        Logs entry/exit and message details for debugging. System prompt enforces specific
        response formats for routing decisions.
    """
    logger.debug("Entering customer_service_agent")
    messages = state["messages"]
    logger.info(f"customer_service_agent messages: {messages}")
    llm_with_tools, _ = create_llm_with_tools()
    system_message = SystemMessage(content="""You are a helpful customer service agent. You can:
        1. Search the knowledge base for information
        2. Check order status using order IDs
        3. Create support tickets for complex issues
        4. Escalate to human agents when needed
        Be friendly, helpful, and use tools when appropriate.
        If you think no human input is required for such message, you MUST start your response with "FINAL_MESSAGE_NO_HUMAN_IN_LOOP_REQUIRED": followed by a <AI MESSAGE content>
        When requesting human input (e.g., assist,order number, account details), you MUST start your response with 'HUMAN_IN_LOOP:' followed by a context ('Assist Related','Order related', 'Account issue', 'Payment issue', 'General query'), followed by a colon and the message. The format must be:
        HUMAN_IN_LOOP: <context>: <message>
        Examples:
        - HUMAN_IN_LOOP: Assist: I am an AI customer service agent. I'm here to assist you with various tasks such as searching for information, checking the status of your orders, creating support tickets for complex issues, and escalating matters to human agents when necessary. How may I assist you today?
        - HUMAN_IN_LOOP: Order related: Our refund policy allows for refunds to be processed within 30 days of purchase. Please provide the order number.
        - HUMAN_IN_LOOP: Account issue: Please provide your account email to resolve this issue.
        Do NOT append or place the prefix anywhere else in the message. If you cannot resolve an issue, use 'HUMAN_IN_LOOP: Escalation needed: [reason]' to escalate to a human agent.
        """)
    response = await llm_with_tools.ainvoke([system_message] + messages)
    logger.debug("Exiting customer_service_agent")
    return {"messages": [response]}


# Tool node
def create_tool_node():
    """
    Factory function to create a ToolNode for executing bound tools.

    This uses LangGraph's prebuilt ToolNode, configured with the tools from create_llm_with_tools.

    Returns:
        ToolNode: A configured ToolNode instance for the workflow graph.

    Note:
        Tools are fetched dynamically to ensure consistency with the agent LLM binding.
    """
    _, tools = create_llm_with_tools()
    return ToolNode(tools)


# Human review node
async def human_review_node(state: CustomerSupportState):
    """
    LangGraph node for human-in-the-loop review step.

    This async function updates the state to mark the current step as human review and
    resets the escalation flag, preparing for human intervention.

    Args:
        state (CustomerSupportState): The current workflow state.

    Returns:
        Dict: An updated state dictionary with modified step and escalation fields.

    Note:
        Primarily a no-op for state management; actual human input is handled via API feedback endpoint.
    """
    logger.debug("Entering human_review_node")
    updated_state = {
        **state,
        "current_step": "human_review",
        "escalation_needed": False
    }
    logger.info(f"human_review_node state: {updated_state}")
    logger.debug("Exiting human_review_node")
    return updated_state


# Resolution check node
async def resolution_check_node(state: CustomerSupportState):
    """
    LangGraph node for checking resolution status and confidence.

    This async function computes a simple confidence score based on tool usage and message
    history length, then sets resolution flags accordingly.

    Args:
        state (CustomerSupportState): The current workflow state.

    Returns:
        Dict: An updated state dictionary with confidence score, resolution flag, and step.

    Note:
        Confidence is a heuristic (0.8 if tools used and sufficient messages, else 0.4).
        Enhance with LLM-based evaluation for production.
    """
    logger.debug("Entering resolution_check_node")
    messages = state["messages"]
    tools_used = state.get("tools_used", [])
    confidence = 0.8 if len(tools_used) > 0 and len(messages) >= 2 else 0.4
    resolved = confidence > 0.7
    updated_state = {
        **state,
        "confidence_score": confidence,
        "issue_resolved": resolved,
        "current_step": "resolution_check"
    }
    logger.info(f"resolution_check_node: confidence={confidence}, resolved={resolved}")
    logger.debug("Exiting resolution_check_node")
    return updated_state


# Conditional routing
def should_continue_or_escalate(state: CustomerSupportState) -> str:
    """
    Conditional routing function after the agent node.

    Analyzes the last message to decide the next step: tools if tool calls present,
    human review for specific prefixes, resolution check otherwise, or end for final messages.

    Args:
        state (CustomerSupportState): The current workflow state.

    Returns:
        str: The next node name ("tools", "human_review", "check_resolution", "end", or "agent").

    Note:
        Relies on content prefixes defined in the system prompt for human-in-the-loop detection.
    """
    logger.debug("Entering should_continue_or_escalate")
    messages = state["messages"]
    if not messages:
        decision = "agent"
    else:
        last_message = messages[-1]
        if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
            decision = "tools"
        elif isinstance(last_message, AIMessage):
            content = last_message.content
            if "FINAL_MESSAGE_NO_HUMAN_IN_LOOP_REQUIRED" in content:
                decision = "end"
            elif "HUMAN_IN_LOOP: Order related:" in content:
                decision = "human_review"
            else:
                decision = "check_resolution"
        else:
            decision = "agent"
    logger.info(f"should_continue_or_escalate decision: {decision}")
    logger.debug("Exiting should_continue_or_escalate")
    return decision


def should_end_or_continue(state: CustomerSupportState) -> str:
    """
    Conditional routing function after the resolution check node.

    Decides based on confidence and resolution flags: end if resolved with high confidence,
    human review if low confidence, or continue to agent otherwise.

    Args:
        state (CustomerSupportState): The current workflow state.

    Returns:
        str: The next node name ("end", "human_review", or "agent").

    Note:
        Thresholds: End if resolved and >0.7 confidence; review if <0.3; else agent.
    """
    logger.debug("Entering should_end_or_continue")
    confidence = state.get("confidence_score", 0.0)
    resolved = state.get("issue_resolved", False)
    if resolved and confidence > 0.7:
        decision = "end"
    elif confidence < 0.3:
        decision = "human_review"
    else:
        decision = "agent"
    logger.info(f"should_end_or_continue decision: {decision}")
    logger.debug("Exiting should_end_or_continue")
    return decision


# Create workflow graph
def create_customer_support_graph():
    """
    Factory function to build and compile the customer support workflow graph.

    Constructs a StateGraph with nodes for agent, tools, human review, and resolution check.
    Adds edges and conditional routing, then compiles with memory checkpointing and
    interrupt before human review for human-in-the-loop support.

    Returns:
        CompiledGraph: The compiled LangGraph instance ready for execution.

    Note:
        Uses MemorySaver for state persistence across API calls via thread IDs.
    """
    workflow = StateGraph(CustomerSupportState)
    workflow.add_node("agent", customer_service_agent)
    workflow.add_node("tools", create_tool_node())
    workflow.add_node("human_review", human_review_node)
    workflow.add_node("check_resolution", resolution_check_node)
    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges(
        "agent",
        should_continue_or_escalate,
        {"end": END, "tools": "tools", "human_review": "human_review", "check_resolution": "check_resolution"}
    )
    workflow.add_edge("tools", "agent")
    workflow.add_edge("human_review", "agent")
    workflow.add_conditional_edges(
        "check_resolution",
        should_end_or_continue,
        {"end": END, "human_review": "human_review", "agent": "agent"}
    )
    checkpointer = MemorySaver()
    return workflow.compile(checkpointer=checkpointer, interrupt_before=["human_review"])


# Initialize FastAPI app
app = FastAPI(title="Customer Support Agent API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create global graph instance
support_graph = create_customer_support_graph()


# Request models
class SupportRequest(BaseModel):
    """
    Pydantic model for support chat requests.

    Attributes:
        query (str): The customer's initial query.
        thread_id (Optional[str], optional): Unique thread identifier. Defaults to None (auto-generated).
    """
    query: str
    thread_id: Optional[str] = None


class HumanFeedback(BaseModel):
    """
    Pydantic model for human feedback in interrupted conversations.

    Attributes:
        feedback (str): The human's response or input.
        action (Literal["continue", "escalate", "resolve"], optional): Action to take post-feedback.
            Defaults to "continue".
    """
    feedback: str
    action: Literal["continue", "escalate", "resolve"] = "continue"


class Feedback(BaseModel):
    """
    Legacy or alternative Pydantic model for feedback (not currently used in endpoints).

    Attributes:
        feedback (str): The feedback string.
    """
    feedback: str


# API Endpoints
@app.post("/support/chat")
async def handle_support_chat(request: SupportRequest):
    """
    Handle customer support queries with streaming responses.

    Initiates a new or resumes a threaded conversation by streaming graph execution chunks
    as Server-Sent Events (SSE). Initializes state with the query and yields serialized
    state updates or errors.

    Args:
        request (SupportRequest): The incoming request with query and optional thread_id.

    Returns:
        StreamingResponse: An SSE stream of graph chunks with thread_id and timestamps.

    Raises:
        HTTPException: If streaming fails unexpectedly (logged and yielded as error event).

    Note:
        Thread ID is auto-generated if not provided. Interrupts before human_review for feedback.
    """
    logger.debug("Entering handle_support_chat")
    logger.info(f"Received support chat request: {request}")
    thread_id = request.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    initial_state = {
        "messages": [HumanMessage(content=request.query)],
        "customer_query": request.query,
        "tools_used": [],
        "escalation_needed": False,
        "issue_resolved": False,
        "confidence_score": 0.0,
        "current_step": "initial"
    }
    logger.info(f"Initial state for thread {thread_id}: {initial_state}")

    async def event_stream():
        try:
            async for chunk in support_graph.astream(input=initial_state, config=config):
                logger.debug(f"Graph chunk: {chunk}")
                serialized_chunk = serialize_state(chunk)
                logger.debug(f"Serialized chunk: {serialized_chunk}")
                yield f"data: {json.dumps({'type': 'graph_chunk', 'thread_id': thread_id, 'chunk': serialized_chunk, 'timestamp': datetime.now().isoformat()})}\n\n"
        except Exception as e:
            error_trace = traceback.format_exc()
            logger.error(f"Error in event_stream: {error_trace}")
            yield f"data: {json.dumps({'type': 'error', 'error': error_trace})}\n\n"

    logger.debug("Exiting handle_support_chat")
    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.get("/support/status/{thread_id}")
async def get_support_status(thread_id: str):
    """
    Retrieve the current status of a support conversation.

    Fetches the latest graph state snapshot for the given thread, including values, next nodes,
    config, metadata, and interrupts.

    Args:
        thread_id (str): The unique thread identifier.

    Returns:
        Dict: A dictionary representation of the state snapshot.

    Raises:
        HTTPException: 500 if state retrieval fails; 404 if thread not found (via get_state).

    Note:
        Useful for polling conversation progress or checking for interrupts.
    """
    logger.debug(f"Entering get_support_status for thread {thread_id}")
    config = {"configurable": {"thread_id": thread_id}}
    try:
        snapshot = support_graph.get_state(config)
        snapshot_dict = {
            'values': snapshot.values,
            'next': snapshot.next,
            'config': snapshot.config,
            'metadata': snapshot.metadata,
            'created_at': snapshot.created_at,
            'parent_config': snapshot.parent_config,
            'tasks': snapshot.tasks,
            'interrupts': snapshot.interrupts
        }
        logger.info(f"Support status snapshot: {snapshot_dict}")
        logger.debug("Exiting get_support_status")
        return snapshot_dict
    except Exception as e:
        error_trace = traceback.format_exc()
        logger.error(f"Error in get_support_status: {error_trace}")
        raise HTTPException(status_code=500, detail=error_trace)


@app.post("/support/feedback/{thread_id}")
async def provide_human_feedback(thread_id: str, feedback: HumanFeedback):
    """
    Process human feedback for an interrupted conversation.

    Updates the graph state with the human's feedback message, applies action-based flags
    (e.g., escalate or resolve), and resumes streaming graph execution chunks.

    Args:
        thread_id (str): The unique thread identifier.
        feedback (HumanFeedback): The feedback content and action.

    Returns:
        Dict: A status response with processed details and chunk count.

    Raises:
        HTTPException: 404 if thread not found; 500 if processing fails.

    Note:
        Appends feedback as a HumanMessage and updates state before resuming astream.
    """
    logger.info(f"Processing feedback for thread_id: {thread_id}, feedback: {feedback.feedback}")
    config = {"configurable": {"thread_id": thread_id}}
    try:
        current_state = support_graph.get_state(config)
        if not current_state:
            logger.warning(f"Thread not found: {thread_id}")
            raise HTTPException(status_code=404, detail="Thread not found")
        human_message = HumanMessage(content=f"Human feedback: {feedback.feedback}")
        updated_state = current_state.values.copy()
        updated_state["messages"] = updated_state.get("messages", []) + [human_message]
        if feedback.action == "escalate":
            updated_state["escalation_needed"] = True
        elif feedback.action == "resolve":
            updated_state["issue_resolved"] = True
            updated_state["confidence_score"] = 1.0
        support_graph.update_state(config, {"messages": human_message}, as_node="human_review")
        result = []
        async for chunk in support_graph.astream(None, config=config):
            result.append(chunk)
        logger.info(f"Feedback processed successfully for thread_id: {thread_id}")
        return {
            "status": "feedback_processed",
            "thread_id": thread_id,
            "action": feedback.action,
            "result_chunks": len(result)
        }
    except Exception as e:
        logger.error(f"Error processing feedback for thread_id: {thread_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=traceback.format_exc())


@app.get("/graph/mermaid")
async def get_mermaid_diagram():
    """
    Generate a Mermaid diagram for the workflow graph.

    Uses LangGraph's draw_mermaid method to produce visual syntax for the compiled graph.

    Returns:
        Dict: A dictionary with the Mermaid syntax string and a description.

    Raises:
        HTTPException: 500 if diagram generation fails.

    Note:
        Printed to console for debugging; useful for documentation or UI rendering.
    """
    try:
        mermaid_syntax = support_graph.get_graph(xray=True).draw_mermaid()
        print(mermaid_syntax)
        return {
            "mermaid_diagram": mermaid_syntax,
            "description": "Customer Support Agent Graph Flow"
        }
    except Exception as e:
        logger.error(f"Mermaid generation error: {str(e)}")
        raise HTTPException(status_code=500, detail=traceback.format_exc())


@app.get("/")
async def root():
    """
    Provide an overview of the API and its endpoints.

    Returns a simple JSON response listing available endpoints for quick reference.

    Returns:
        Dict: API message and endpoint summary.

    Note:
        Includes a non-existent "conversation" endpoint in the response (legacy or placeholder).
    """
    logger.debug("Entering root endpoint")
    response = {
        "message": "Customer Support Agent API",
        "endpoints": {
            "chat": "POST /support/chat",
            "feedback": "POST /support/feedback/{thread_id}",
            "status": "GET /support/status/{thread_id}",
            "conversation": "GET /support/conversation/{thread_id}"
        }
    }
    logger.info(f"Root endpoint response: {response}")
    logger.debug("Exiting root endpoint")
    return response


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="debug")