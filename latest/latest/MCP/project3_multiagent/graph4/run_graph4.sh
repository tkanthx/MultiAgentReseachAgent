#!/bin/bash

# Set PYTHONPATH to include the latest/latest directory so MCP module can be found
export PYTHONPATH="/mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest:$PYTHONPATH"

# Load environment variables
export $(cat /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/latest/latest/.env | xargs)

# Activate virtual environment and run the script
source /mnt/c/Users/tarun.kanth/projects/MultiAgentReseachAgent/.venv/bin/activate
python graph4_main.py
