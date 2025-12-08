"""
Streamlit Chatbot for Multi-Agent Research System

Run with: streamlit run chatbot_streamlit.py
"""

import streamlit as st
import asyncio
import sys
from pathlib import Path

# Add parent directories to path for imports
# This adds .../latest/latest/ to the path so imports like "from MCP.project3_multiagent..." work
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

# Import run_query from the same directory
from graph4_main import run_query

# Configure page
st.set_page_config(
    page_title="Multi-Agent Research Assistant",
    page_icon="🤖",
    layout="wide"
)

# Initialize session state for chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

if "enabled_agents" not in st.session_state:
    st.session_state.enabled_agents = [
        "web_researcher",
        "data_researcher",
        "chart_generator",
        "chart_summarizer",
        "synthesizer"
    ]

# Sidebar configuration
with st.sidebar:
    st.title("⚙️ Configuration")

    st.subheader("Enabled Agents")
    available_agents = [
        "web_researcher",
        "data_researcher",
        "chart_generator",
        "chart_summarizer",
        "synthesizer"
    ]

    st.session_state.enabled_agents = st.multiselect(
        "Select agents to enable:",
        available_agents,
        default=st.session_state.enabled_agents
    )

    st.divider()

    st.subheader("Example Queries")
    example_queries = [
        "What are our top 3 customer deals? Chart the deal value for each.",
        "Chart the current market capitalization of the top 5 banks in the US",
        "Identify our pending deals and provide analysis",
    ]

    for i, example in enumerate(example_queries, 1):
        if st.button(f"Example {i}", key=f"example_{i}"):
            st.session_state.messages.append({"role": "user", "content": example})
            st.rerun()

    st.divider()

    if st.button("🗑️ Clear Chat History"):
        st.session_state.messages = []
        st.rerun()

# Main chat interface
st.title("🤖 Multi-Agent Research Assistant")
st.caption("Ask me anything! I'll use multiple AI agents to research and answer your question.")

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("What would you like to know?"):
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Display user message
    with st.chat_message("user"):
        st.markdown(prompt)

    # Display assistant response
    with st.chat_message("assistant"):
        with st.spinner("🔍 Agents are working on your query..."):
            try:
                # Run the query through the multi-agent system
                response = asyncio.run(
                    run_query(
                        query=prompt,
                        enabled_agents=st.session_state.enabled_agents
                    )
                )

                st.markdown(response)

                # Add assistant response to chat history
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": response
                })

            except Exception as e:
                error_msg = f"❌ Error: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg
                })

# Footer
st.divider()
st.caption("Powered by Multi-Agent Research System | Using LangGraph & AWS Bedrock")
