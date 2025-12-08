# Multi-Agent Research Assistant Chatbot

This directory contains three different chatbot implementations for the multi-agent research system.

## 🎯 Available Options

### 1. Streamlit Chatbot (Recommended for Beginners)
**File:** `chatbot_streamlit.py`

**Features:**
- ✨ Beautiful, modern UI
- 💬 Chat history
- ⚙️ Agent selection sidebar
- 📝 Example queries
- 🗑️ Clear chat button

**Best for:** Quick demos, internal use, data scientists

### 2. Gradio Chatbot
**File:** `chatbot_gradio.py`

**Features:**
- 🎨 Clean interface
- 💬 Chat interface
- ⚙️ Agent configuration
- 📝 Example queries
- 🌐 Easy sharing (with `share=True`)

**Best for:** ML demos, quick prototypes, sharing with others

### 3. FastAPI REST API
**File:** `chatbot_api.py`

**Features:**
- 🌐 Full REST API
- 📄 Built-in HTML frontend
- 📚 OpenAPI documentation
- 🔌 Easy integration with other apps
- ⚡ High performance

**Best for:** Production, integration with other systems, mobile apps

---

## 📦 Installation

### Install Required Dependencies

```bash
# Navigate to project directory
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent

# Activate virtual environment
source .venv/bin/activate

# Install chatbot dependencies
pip install streamlit gradio fastapi uvicorn
```

---

## 🚀 Usage

### Option 1: Run Streamlit Chatbot

```bash
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/MCP/project3_multiagent/graph4

streamlit run chatbot_streamlit.py
```

Then open your browser to: **http://localhost:8501**

**Features in Action:**
- Type your question in the chat input
- Select which agents to enable in the sidebar
- Click example queries to try them out
- View chat history as you interact

---

### Option 2: Run Gradio Chatbot

```bash
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/MCP/project3_multiagent/graph4

python chatbot_gradio.py
```

Then open your browser to: **http://localhost:7860**

**Sharing Option:**
To create a public shareable link, edit `chatbot_gradio.py` and change:
```python
demo.launch(share=True)  # Creates a public URL
```

---

### Option 3: Run FastAPI Chatbot

```bash
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/MCP/project3_multiagent/graph4

uvicorn chatbot_api:app --reload --port 8000
```

Then open your browser to: **http://localhost:8000**

**API Documentation:**
- Web Interface: http://localhost:8000
- API Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

**API Endpoints:**

```bash
# Health check
curl http://localhost:8000/health

# List available agents
curl http://localhost:8000/api/agents

# Send a query
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are our top 3 customer deals?",
    "enabled_agents": ["web_researcher", "data_researcher", "synthesizer"]
  }'
```

---

## 🎨 Customization

### Modify Enabled Agents

Default agents:
```python
enabled_agents = [
    "web_researcher",
    "data_researcher",
    "chart_generator",
    "chart_summarizer",
    "synthesizer"
]
```

To add/remove agents, modify the agent lists in each chatbot file.

### Add Example Queries

Edit the `EXAMPLES` or `example_queries` list in each file:

```python
example_queries = [
    "Your custom query here",
    "Another example query",
]
```

### Change Styling

**Streamlit:** Modify CSS in `st.markdown()` with `unsafe_allow_html=True`

**Gradio:** Change theme:
```python
demo = gr.Blocks(theme=gr.themes.Monochrome())
# Options: Soft(), Base(), Monochrome(), Glass()
```

**FastAPI:** Edit the HTML/CSS in the `root()` function

---

## 🔧 Troubleshooting

### Issue: ModuleNotFoundError

**Solution:** Ensure you're in the correct directory and virtual environment:
```bash
source /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/.venv/bin/activate
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/MCP/project3_multiagent/graph4
```

### Issue: Port already in use

**Solution:** Use a different port:
```bash
# Streamlit
streamlit run chatbot_streamlit.py --server.port 8502

# Gradio
# Edit chatbot_gradio.py and change server_port=7861

# FastAPI
uvicorn chatbot_api:app --port 8001
```

### Issue: Graph build errors

**Solution:** Ensure all environment variables are set:
```bash
export OPENAI_API_KEY="your-key"
export TAVILY_API_KEY="your-key"
export LANGSMITH_API_KEY="your-key"
```

Or create a `.env` file in the project root.

---

## 📊 Comparison

| Feature | Streamlit | Gradio | FastAPI |
|---------|-----------|--------|---------|
| Ease of Setup | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| UI Customization | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| Performance | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| API Integration | ⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| Sharing | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| Production Ready | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |

---

## 🎯 Use Cases

### Streamlit
- Internal demos
- Quick prototypes
- Data exploration
- Team presentations

### Gradio
- ML model demos
- Quick sharing with stakeholders
- Public demos
- Educational purposes

### FastAPI
- Production deployments
- Integration with mobile apps
- Microservices architecture
- Third-party integrations
- High-traffic applications

---

## 🔐 Security Notes

For production deployments:

1. **Add Authentication:**
   - Streamlit: Use `streamlit-authenticator`
   - Gradio: Use `auth` parameter
   - FastAPI: Implement OAuth2/JWT

2. **Rate Limiting:**
   - Add rate limiting to prevent abuse
   - Use libraries like `slowapi` for FastAPI

3. **Environment Variables:**
   - Never commit API keys
   - Use `.env` files (add to `.gitignore`)
   - Use AWS Secrets Manager in production

4. **CORS Configuration:**
   - Restrict allowed origins in FastAPI
   - Only allow trusted domains

---

## 📝 Example Queries to Try

1. **Data Analysis:**
   - "What are our top 3 customer deals? Chart the deal value for each."
   - "Show me pending deals and their total value"

2. **Research:**
   - "What are the regulatory changes affecting fintech companies?"
   - "Research the top 5 banks by market cap"

3. **Combined:**
   - "Identify our pending deals, research regulatory changes, and provide value propositions"

---

## 🚀 Next Steps

1. **Try all three chatbots** to see which you prefer
2. **Customize** the UI and agents to your needs
3. **Add authentication** if deploying publicly
4. **Monitor usage** with logging and analytics
5. **Deploy** to cloud (AWS, GCP, Azure, Heroku)

---

## 📚 Additional Resources

- [Streamlit Documentation](https://docs.streamlit.io/)
- [Gradio Documentation](https://gradio.app/docs/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)

---

**Created:** November 22, 2025
**Author:** Claude Code Assistant
**Project:** Multi-Agent Research System
