#!/bin/bash
# Launch Gradio chatbot with environment variables from .env file

set -a  # automatically export all variables
source /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/.env
set +a

# Activate virtual environment
source /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/.venv/bin/activate

# Navigate to graph4 directory
cd /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/MCP/project3_multiagent/graph4

# Launch Gradio
python chatbot_gradio.py
