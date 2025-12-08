#!/bin/bash
# Quick launcher for Multi-Agent Research Chatbots

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}================================${NC}"
echo -e "${BLUE}Multi-Agent Research Chatbot${NC}"
echo -e "${BLUE}================================${NC}"
echo ""

# Check if virtual environment is activated
if [[ -z "$VIRTUAL_ENV" ]]; then
    echo -e "${YELLOW}Virtual environment not activated!${NC}"
    echo "Activating virtual environment..."
    source /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/.venv/bin/activate
fi

# Check if dependencies are installed
echo "Checking dependencies..."
if ! python -c "import streamlit" 2>/dev/null; then
    echo -e "${YELLOW}Installing chatbot dependencies...${NC}"
    pip install -r chatbot_requirements.txt
else
    echo -e "${GREEN}✓ Dependencies already installed${NC}"
fi

echo ""
echo "Choose your chatbot interface:"
echo "1) Streamlit (Recommended - Most visual)"
echo "2) Gradio (Easy sharing)"
echo "3) FastAPI (Production-ready API)"
echo "4) Install dependencies only"
echo ""
read -p "Enter your choice (1-4): " choice

case $choice in
    1)
        echo -e "${GREEN}Launching Streamlit chatbot...${NC}"
        echo "Opening browser at http://localhost:8501"
        streamlit run chatbot_streamlit.py
        ;;
    2)
        echo -e "${GREEN}Launching Gradio chatbot...${NC}"
        echo "Opening browser at http://localhost:7860"
        python chatbot_gradio.py
        ;;
    3)
        echo -e "${GREEN}Launching FastAPI chatbot...${NC}"
        echo "Opening browser at http://localhost:8000"
        echo "API docs at http://localhost:8000/docs"
        uvicorn chatbot_api:app --reload --port 8000
        ;;
    4)
        echo -e "${GREEN}Dependencies already checked/installed${NC}"
        echo "Run this script again to launch a chatbot"
        ;;
    *)
        echo "Invalid choice. Please run again and choose 1-4"
        exit 1
        ;;
esac
