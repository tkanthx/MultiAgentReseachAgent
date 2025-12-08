"""
FastAPI REST API for Multi-Agent Research System

Run with: uvicorn chatbot_api:app --reload --port 8000
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Optional
import sys
from pathlib import Path

# Add parent directories to path for imports
# This adds .../latest/latest/ to the path so imports like "from MCP.project3_multiagent..." work
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

# Import run_query from the same directory
from graph4_main import run_query

# Initialize FastAPI app
app = FastAPI(
    title="Multi-Agent Research API",
    description="REST API for multi-agent research assistant",
    version="1.0.0"
)

# Enable CORS for web frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response models
class QueryRequest(BaseModel):
    query: str
    enabled_agents: Optional[List[str]] = [
        "web_researcher",
        "data_researcher",
        "chart_generator",
        "chart_summarizer",
        "synthesizer"
    ]


class QueryResponse(BaseModel):
    query: str
    answer: str
    enabled_agents: List[str]


class HealthResponse(BaseModel):
    status: str
    message: str


# API Endpoints
@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve a simple HTML chatbot interface"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Multi-Agent Research Assistant</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                height: 100vh;
                display: flex;
                justify-content: center;
                align-items: center;
                padding: 20px;
            }
            .container {
                background: white;
                border-radius: 20px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                width: 100%;
                max-width: 800px;
                height: 90vh;
                display: flex;
                flex-direction: column;
            }
            .header {
                padding: 20px 30px;
                border-bottom: 1px solid #e0e0e0;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                border-radius: 20px 20px 0 0;
            }
            .header h1 {
                font-size: 24px;
                margin-bottom: 5px;
            }
            .header p {
                font-size: 14px;
                opacity: 0.9;
            }
            .chat-area {
                flex: 1;
                overflow-y: auto;
                padding: 20px 30px;
                background: #f8f9fa;
            }
            .message {
                margin-bottom: 20px;
                display: flex;
                gap: 10px;
            }
            .message.user {
                justify-content: flex-end;
            }
            .message-content {
                max-width: 70%;
                padding: 12px 18px;
                border-radius: 18px;
                line-height: 1.5;
            }
            .user .message-content {
                background: #667eea;
                color: white;
            }
            .assistant .message-content {
                background: white;
                border: 1px solid #e0e0e0;
            }
            .input-area {
                padding: 20px 30px;
                border-top: 1px solid #e0e0e0;
                display: flex;
                gap: 10px;
            }
            #queryInput {
                flex: 1;
                padding: 12px 18px;
                border: 2px solid #e0e0e0;
                border-radius: 25px;
                font-size: 15px;
                outline: none;
                transition: border-color 0.3s;
            }
            #queryInput:focus {
                border-color: #667eea;
            }
            #sendBtn {
                padding: 12px 30px;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                border: none;
                border-radius: 25px;
                font-size: 15px;
                font-weight: 600;
                cursor: pointer;
                transition: transform 0.2s;
            }
            #sendBtn:hover {
                transform: scale(1.05);
            }
            #sendBtn:disabled {
                opacity: 0.5;
                cursor: not-allowed;
            }
            .loading {
                display: inline-block;
                width: 8px;
                height: 8px;
                border-radius: 50%;
                background: #667eea;
                animation: bounce 1.4s infinite ease-in-out both;
            }
            .loading:nth-child(2) {
                animation-delay: -0.32s;
            }
            .loading:nth-child(3) {
                animation-delay: -0.16s;
            }
            @keyframes bounce {
                0%, 80%, 100% {
                    transform: scale(0);
                }
                40% {
                    transform: scale(1);
                }
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🤖 Multi-Agent Research Assistant</h1>
                <p>Ask me anything! I'll use multiple AI agents to help you.</p>
            </div>
            <div class="chat-area" id="chatArea">
                <div class="message assistant">
                    <div class="message-content">
                        👋 Hello! I'm your multi-agent research assistant. How can I help you today?
                    </div>
                </div>
            </div>
            <div class="input-area">
                <input type="text" id="queryInput" placeholder="Type your question here..." />
                <button id="sendBtn" onclick="sendQuery()">Send 🚀</button>
            </div>
        </div>

        <script>
            const chatArea = document.getElementById('chatArea');
            const queryInput = document.getElementById('queryInput');
            const sendBtn = document.getElementById('sendBtn');

            queryInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') sendQuery();
            });

            async function sendQuery() {
                const query = queryInput.value.trim();
                if (!query) return;

                // Add user message
                addMessage(query, 'user');
                queryInput.value = '';
                sendBtn.disabled = true;

                // Show loading
                const loadingId = addLoadingMessage();

                try {
                    const response = await fetch('/api/query', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: JSON.stringify({ query: query })
                    });

                    const data = await response.json();

                    // Remove loading and add response
                    removeLoadingMessage(loadingId);
                    addMessage(data.answer, 'assistant');

                } catch (error) {
                    removeLoadingMessage(loadingId);
                    addMessage('❌ Error: ' + error.message, 'assistant');
                }

                sendBtn.disabled = false;
                queryInput.focus();
            }

            function addMessage(content, role) {
                const messageDiv = document.createElement('div');
                messageDiv.className = `message ${role}`;
                messageDiv.innerHTML = `
                    <div class="message-content">${content}</div>
                `;
                chatArea.appendChild(messageDiv);
                chatArea.scrollTop = chatArea.scrollHeight;
            }

            function addLoadingMessage() {
                const loadingId = 'loading-' + Date.now();
                const messageDiv = document.createElement('div');
                messageDiv.className = 'message assistant';
                messageDiv.id = loadingId;
                messageDiv.innerHTML = `
                    <div class="message-content">
                        <span class="loading"></span>
                        <span class="loading"></span>
                        <span class="loading"></span>
                        Agents are working...
                    </div>
                `;
                chatArea.appendChild(messageDiv);
                chatArea.scrollTop = chatArea.scrollHeight;
                return loadingId;
            }

            function removeLoadingMessage(loadingId) {
                const element = document.getElementById(loadingId);
                if (element) element.remove();
            }
        </script>
    </body>
    </html>
    """


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "message": "Multi-Agent Research API is running"
    }


@app.post("/api/query", response_model=QueryResponse)
async def process_query(request: QueryRequest):
    """
    Process a user query through the multi-agent system.

    Args:
        request: QueryRequest with query string and optional enabled agents

    Returns:
        QueryResponse with the final answer
    """
    try:
        # Run query through multi-agent system
        answer = await run_query(
            query=request.query,
            enabled_agents=request.enabled_agents
        )

        return QueryResponse(
            query=request.query,
            answer=answer,
            enabled_agents=request.enabled_agents
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/agents")
async def list_agents():
    """List all available agents"""
    return {
        "agents": [
            {
                "name": "web_researcher",
                "description": "Searches the web for information"
            },
            {
                "name": "data_researcher",
                "description": "Queries internal databases (Postgres, Pinecone)"
            },
            {
                "name": "chart_generator",
                "description": "Creates visualizations and charts"
            },
            {
                "name": "chart_summarizer",
                "description": "Summarizes chart content"
            },
            {
                "name": "synthesizer",
                "description": "Synthesizes information into final answer"
            }
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
