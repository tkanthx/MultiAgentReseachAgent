# 🚀 Quick Start Guide - Multi-Agent Research Chatbot

## ✅ Everything is Ready!

All imports have been fixed and three chatbot interfaces are ready to use!

---

## 🎯 Easiest Way to Launch (Recommended)

Simply run one of these scripts - they handle everything automatically:

### **Option 1: Streamlit (Most Beautiful)**
```bash
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/MCP/project3_multiagent/graph4

./launch_streamlit.sh
```
Opens at: **http://localhost:8501**

### **Option 2: Gradio (Easy Sharing)**
```bash
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/MCP/project3_multiagent/graph4

./launch_gradio.sh
```
Opens at: **http://localhost:7860**

### **Option 3: FastAPI (REST API + Web UI)**
```bash
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/MCP/project3_multiagent/graph4

./launch_fastapi.sh
```
Opens at: **http://localhost:8000**
API Docs: **http://localhost:8000/docs**

---

## 📝 What the Launch Scripts Do

The launch scripts automatically:
1. ✅ Load environment variables from `.env` file
2. ✅ Activate the virtual environment
3. ✅ Navigate to the correct directory
4. ✅ Launch the chatbot

No manual setup needed!

---

## 🎯 Example Queries to Try

Once the chatbot is running, try these queries:

1. **"What are our top 3 customer deals? Chart the deal value for each."**
2. **"Analyze our pending deals and provide insights"**
3. **"Chart the current market capitalization of the top 5 banks in the US"**
4. **"Research recent fintech regulations and summarize key changes"**

---

## 🔧 Manual Launch (Alternative Method)

If you prefer to launch manually:

### **Streamlit:**
```bash
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/MCP/project3_multiagent/graph4

# Load environment variables
set -a && source ../../.env && set +a

# Activate virtual environment
source /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/.venv/bin/activate

# Run
streamlit run chatbot_streamlit.py
```

### **Gradio:**
```bash
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/MCP/project3_multiagent/graph4

# Load environment variables
set -a && source ../../.env && set +a

# Activate virtual environment
source /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/.venv/bin/activate

# Run
python chatbot_gradio.py
```

### **FastAPI:**
```bash
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/MCP/project3_multiagent/graph4

# Load environment variables
set -a && source ../../.env && set +a

# Activate virtual environment
source /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/.venv/bin/activate

# Run
uvicorn chatbot_api:app --reload --port 8000
```

---

## ❗ Troubleshooting

### Issue: "Permission denied" when running launch script

**Solution:**
```bash
chmod +x launch_streamlit.sh
./launch_streamlit.sh
```

### Issue: Environment variables not loaded

**Solution:** Make sure the `.env` file exists at:
```
/mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/.env
```

And contains:
```
OPENAI_API_KEY=your-key
TAVILY_API_KEY=your-key
LANGSMITH_API_KEY=your-key
```

### Issue: "streamlit: command not found"

**Solution:** Activate virtual environment first:
```bash
source /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/.venv/bin/activate
```

### Issue: Import errors

**Solution:** All import errors have been fixed! The scripts handle the Python path automatically. If you still see issues, try:
```bash
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/MCP/project3_multiagent/graph4
./launch_streamlit.sh
```

### Issue: Port already in use

**Solution:** Either:
1. Kill the existing process:
   ```bash
   pkill -f streamlit
   # or
   pkill -f gradio
   # or
   pkill -f uvicorn
   ```

2. Or use a different port:
   ```bash
   streamlit run chatbot_streamlit.py --server.port 8502
   ```

---

## 🎉 Success!

Your chatbot should now be running! Features include:

- **💬 Interactive chat interface**
- **⚙️ Agent selection** (choose which agents to enable)
- **📝 Example queries** (click to try)
- **🗑️ Clear chat history**
- **🔄 Real-time responses** from your multi-agent system

---

## 📊 Understanding Your Multi-Agent System

When you ask a question, here's what happens:

1. **Planner Agent** - Creates an execution plan
2. **Executor Agent** - Decides which agent to call next
3. **Specialist Agents** - Execute tasks:
   - `web_researcher` - Searches the web
   - `data_researcher` - Queries your databases
   - `chart_generator` - Creates visualizations
   - `chart_summarizer` - Summarizes charts
4. **Synthesizer Agent** - Creates the final answer

All of this happens automatically when you ask a question in the chatbot!

---

## 🚀 Next Steps

1. ✅ **Launch a chatbot** using the scripts above
2. ✅ **Try example queries** to see it in action
3. ✅ **Customize** the UI if needed
4. ✅ **Deploy** to production when ready

---

## 📞 Need More Help?

- **Detailed Guide:** See `CHATBOT_README.md`
- **Full Summary:** See `CHATBOT_SUMMARY.md`
- **AWS Setup:** See `GATEWAY_SETUP_GUIDE.md`

---

**Let's get started!** Run this command now:

```bash
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/MCP/project3_multiagent/graph4
./launch_streamlit.sh
```

Then open **http://localhost:8501** and start chatting! 🎊
