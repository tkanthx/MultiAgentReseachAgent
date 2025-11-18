# Customer Support Agent API

## Overview

This project implements a conversational AI-powered customer support agent using **LangGraph** for workflow orchestration and **FastAPI** for the API layer. The agent handles customer queries by:

- Searching a knowledge base for common issues (e.g., refunds, shipping).
- Checking order status via order ID.
- Creating support tickets for unresolved issues.
- Escalating complex cases to human agents.

The system supports multi-turn conversations with human-in-the-loop intervention, streaming responses, and state persistence across sessions. It uses **OpenAI's GPT-4** as the underlying LLM, bound to custom tools for actions.

Key features:
- **Stateful Workflows**: Conversations are tracked via thread IDs with memory checkpoints.
- **Human-in-the-Loop**: The agent can pause for human input (e.g., for order numbers or escalations).
- **Tool Integration**: Dynamic tool calls for knowledge retrieval, order checks, ticketing, and escalation.
- **Streaming API**: Real-time event-streamed responses for interactive chat experiences.
- **Error Handling & Logging**: Comprehensive logging and graceful error responses.

The workflow graph includes nodes for agent reasoning, tool execution, human review, and resolution checks, with conditional routing based on confidence scores and message content.

## Architecture

- **LangGraph Workflow**:
  - **Agent Node**: LLM-driven reasoning with tool binding.
  - **Tools Node**: Executes bound tools (e.g., order status check).
  - **Human Review Node**: Pauses for human feedback.
  - **Resolution Check Node**: Evaluates confidence and resolution status.
  - Conditional edges route based on tool calls, escalation flags, or resolution thresholds.

- **FastAPI Layer**: Handles HTTP requests, streams SSE (Server-Sent Events), and manages thread states.

- **State Schema**: Extends `MessagesState` with custom fields like `customer_query`, `tools_used`, `escalation_needed`, `issue_resolved`, `confidence_score`, and `current_step`.

For a visual representation of the graph, query the `/graph/mermaid` endpoint to get Mermaid syntax for rendering.

## Prerequisites

- Python 3.10+.
- OpenAI API key (set as environment variable `OPENAI_API_KEY`).

## Installation

1. Clone the repository:
   ```
   git clone <your-repo-url>
   cd customer-support-agent-api
   ```

2. Create a virtual environment and activate it:
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

   **requirements.txt** (create this file if not present):
   ```
   fastapi==0.104.1
   uvicorn[standard]==0.24.0
   langchain-openai==0.1.0
   langgraph==0.0.18
   langchain-core==0.1.0
   pydantic==2.5.0
   asyncio
   json
   traceback
   uuid
   datetime
   typing
   operator
   ```

4. Set your OpenAI API key:
   ```
   export OPENAI_API_KEY="your-openai-api-key"
   ```

## Running the Application

Start the FastAPI server:
```
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at `http://localhost:8000`. Visit `http://localhost:8000/docs` for interactive Swagger UI docs or `http://localhost:8000/redoc` for ReDoc.

## Usage

### Starting a Conversation
Send a POST request to `/support/chat` with a query:

**Request Body** (JSON):
```json
{
  "query": "I need to check the status of my order ORD001.",
  "thread_id": "optional-thread-id"  // Omit for auto-generation
}
```

**Response**: Streaming SSE with graph chunks (state updates, messages, etc.):
```
data: {"type": "graph_chunk", "thread_id": "abc123", "chunk": {...}, "timestamp": "2024-01-15T10:30:00"}

data: {"type": "graph_chunk", "thread_id": "abc123", "chunk": {...}, "timestamp": "2024-01-15T10:30:01"}
```

### Providing Human Feedback
If the agent requests input (e.g., via `HUMAN_IN_LOOP:` prefix), use POST `/support/feedback/{thread_id}`:

**Request Body** (JSON):
```json
{
  "feedback": "The order number is ORD001. Proceed with status check.",
  "action": "continue"  // Options: "continue", "escalate", "resolve"
}
```

**Response** (JSON):
```json
{
  "status": "feedback_processed",
  "thread_id": "abc123",
  "action": "continue",
  "result_chunks": 3
}
```

### Checking Conversation Status
GET `/support/status/{thread_id}`:

**Response** (JSON): Snapshot of the current graph state (values, next nodes, interrupts, etc.).

### Graph Visualization
GET `/graph/mermaid`:

**Response** (JSON):
```json
{
  "mermaid_diagram": "graph TD\nSTART --> agent\n...",
  "description": "Customer Support Agent Graph Flow"
}
```

## API Endpoints Summary

| Endpoint                  | Method | Description                          | Parameters                  |
|---------------------------|--------|--------------------------------------|-----------------------------|
| `/`                       | GET    | API overview.                        | -                           |
| `/support/chat`           | POST   | Start/stream a support conversation. | `query` (str, req), `thread_id` (str, opt) |
| `/support/feedback/{thread_id}` | POST | Provide human feedback/action.     | `feedback` (str, req), `action` (enum, opt) |
| `/support/status/{thread_id}`   | GET  | Get conversation state snapshot.     | `thread_id` (path, req)     |
| `/graph/mermaid`          | GET    | Get Mermaid diagram of workflow.     | -                           |

## Tools and Knowledge Base

The agent uses these predefined tools:

- **`search_knowledge_base(query: str)`**: Searches static KB for topics like refunds, shipping.
- **`check_order_status(order_id: str)`**: Queries mock order database.
- **`escalate_to_human(reason: str, customer_info: str)`**: Generates escalation ticket.
- **`create_support_ticket(issue: str, priority: str)`**: Creates a priority-based ticket.

Knowledge base is hardcoded; extend in the `search_knowledge_base` function for production.

## Development Notes

- **Logging**: Configured at INFO level; adjust in code for DEBUG.
- **Confidence Scoring**: Simple heuristic in `resolution_check_node`; enhance with LLM evaluation.
- **Interruptions**: Graph interrupts before `human_review` for human-in-the-loop.
- **Serialization**: Custom serializers handle LangChain messages for JSON streaming.
- **Testing**: Add unit tests for nodes/tools using `pytest`. Mock LLM responses for isolation.

## Contributing

1. Fork the repo.
2. Create a feature branch (`git checkout -b feature/my-feature`).
3. Commit changes (`git commit -m 'Add my feature'`).
4. Push to branch (`git push origin feature/my-feature`).
5. Open a Pull Request.

Report issues via GitHub Issues.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Built with [LangChain](https://langchain.com/) and [LangGraph](https://langchain-ai.github.io/langgraph/).
- API framework: [FastAPI](https://fastapi.tiangolo.com/).
- LLM: [OpenAI GPT-4](https://platform.openai.com/docs/models/gpt-4).