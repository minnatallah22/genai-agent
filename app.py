"""Streamlit chat agent: our own message list and tool loop, no LLM frameworks."""
import os

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

from tools import TOOLS, run_tool

load_dotenv()
MODEL = os.getenv("MODEL", "openai/gpt-oss-20b")
MAX_STEPS = 5  # stops an endless tool loop
DEFAULT_PROMPT = "You are a helpful assistant. Use the tools when they help you answer."

st.set_page_config(page_title="Agent Chat", page_icon="🤖")
st.title("🤖 Agent Chat")

with st.sidebar:
    system_prompt = st.text_area("System prompt", DEFAULT_PROMPT)
    temperature = st.slider("Temperature", 0.0, 2.0, 0.7, 0.1)
    max_tokens = st.number_input("Maximum tokens", 100, 8000, 1024, 100)
    if st.button("New conversation"):
        st.session_state.messages = []

# The history lives in session_state so it survives Streamlit reruns.
if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    if message["role"] in ("user", "assistant") and message.get("content"):
        st.chat_message(message["role"]).markdown(message["content"])


def run_agent(client):
    """Call the model, run any tools it asks for, repeat until it answers."""
    for _ in range(MAX_STEPS):
        system = {"role": "system", "content": system_prompt}
        response = client.chat.completions.create(
            model=MODEL,
            messages=[system] + st.session_state.messages,  # whole list every turn
            tools=TOOLS,
            temperature=temperature,
            max_tokens=int(max_tokens),
        )
        reply = response.choices[0].message
        message = {"role": "assistant", "content": reply.content or ""}
        if reply.tool_calls:
            message["tool_calls"] = [call.model_dump() for call in reply.tool_calls]
        st.session_state.messages.append(message)

        if not reply.tool_calls:
            return reply.content or "No answer. Try increasing Maximum tokens."

        for call in reply.tool_calls:
            result = run_tool(call.function.name, call.function.arguments)
            st.caption(f"🔧 {call.function.name}({call.function.arguments}) → {result}")
            st.session_state.messages.append(
                {"role": "tool", "tool_call_id": call.id, "content": result})
    return "Stopped: too many tool steps."


if prompt := st.chat_input("Ask me anything"):
    st.chat_message("user").markdown(prompt)
    start = len(st.session_state.messages)
    st.session_state.messages.append({"role": "user", "content": prompt})
    try:
        client = OpenAI(
            api_key=os.getenv("API_KEY"),
            base_url=os.getenv("BASE_URL", "https://api.groq.com/openai/v1"),
        )
        with st.chat_message("assistant"):
            st.markdown(run_agent(client))
    except Exception as error:
        del st.session_state.messages[start:]  # drop the failed turn
        st.error(f"Request failed: {error}")
