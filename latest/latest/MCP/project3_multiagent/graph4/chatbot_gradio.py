"""
Gradio Chatbot for Multi-Agent Research System

Run with: python chatbot_gradio.py
"""

import gradio as gr
import asyncio
import sys
from pathlib import Path

# Add parent directories to path for imports
# This adds .../latest/latest/ to the path so imports like "from MCP.project3_multiagent..." work
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

# Import run_query from the same directory
from graph4_main import run_query


def chat_response(message, history, enabled_agents):
    """
    Process user message and return agent response.

    Args:
        message: User's input message
        history: Chat history (list of [user_msg, bot_msg] pairs)
        enabled_agents: List of selected agents to enable

    Returns:
        str: Agent's response
    """
    try:
        # Run query through multi-agent system
        response = asyncio.run(
            run_query(
                query=message,
                enabled_agents=enabled_agents
            )
        )
        return response
    except Exception as e:
        return f"❌ Error: {str(e)}"


# Define available agents
AVAILABLE_AGENTS = [
    "web_researcher",
    "data_researcher",
    "chart_generator",
    "chart_summarizer",
    "synthesizer"
]

# Example queries
EXAMPLES = [
    "What are our top 3 customer deals? Chart the deal value for each.",
    "Chart the current market capitalization of the top 5 banks in the US",
    "Identify our pending deals and provide analysis",
]

# Create Gradio interface
with gr.Blocks(title="Multi-Agent Research Assistant", theme=gr.themes.Soft()) as demo:
    gr.Markdown(
        """
        # 🤖 Multi-Agent Research Assistant

        Ask me anything! I'll use multiple AI agents to research and answer your question.
        """
    )

    with gr.Row():
        with gr.Column(scale=3):
            # Chat interface
            chatbot = gr.Chatbot(
                label="Chat",
                height=500,
                show_copy_button=True,
                avatar_images=(None, "🤖")
            )

            with gr.Row():
                msg = gr.Textbox(
                    label="Your Message",
                    placeholder="What would you like to know?",
                    scale=4,
                    lines=2
                )
                submit_btn = gr.Button("Send 🚀", variant="primary", scale=1)

            with gr.Row():
                clear_btn = gr.Button("🗑️ Clear Chat")

        with gr.Column(scale=1):
            gr.Markdown("### ⚙️ Configuration")

            # Agent selection
            agent_selector = gr.CheckboxGroup(
                choices=AVAILABLE_AGENTS,
                value=AVAILABLE_AGENTS,
                label="Enabled Agents",
                info="Select which agents to use"
            )

            gr.Markdown("### 📝 Example Queries")

            for example in EXAMPLES:
                gr.Button(example, size="sm").click(
                    lambda x=example: x,
                    outputs=msg
                )

    # Define chat behavior
    def respond(message, chat_history, agents):
        if not agents:
            bot_message = "⚠️ Please select at least one agent."
        else:
            bot_message = chat_response(message, chat_history, agents)

        chat_history.append([message, bot_message])
        return "", chat_history

    # Connect events
    msg.submit(respond, [msg, chatbot, agent_selector], [msg, chatbot])
    submit_btn.click(respond, [msg, chatbot, agent_selector], [msg, chatbot])
    clear_btn.click(lambda: None, None, chatbot, queue=False)

    gr.Markdown(
        """
        ---
        **Powered by Multi-Agent Research System** | Using LangGraph & AWS Bedrock
        """
    )

# Launch the app
if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,  # Set to True to create a public link
        show_error=True
    )
