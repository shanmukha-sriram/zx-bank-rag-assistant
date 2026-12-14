# ruff: noqa: BLE001, S110
import os
import sys
from pathlib import Path

# This file is called app.py, which clashes with the `app` package. Putting the project
# root first on sys.path makes `from app...` resolve to the package, not to this file.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# Streamlit Cloud keeps secrets in st.secrets; the rest of the code reads os.environ.
try:
    for _key, _value in st.secrets.items():
        if isinstance(_value, (str, int, float)):
            os.environ.setdefault(_key, str(_value))
except Exception:
    pass  # no secrets configured (local development uses .env)

# docker-compose sets API_URL and the UI talks to the FastAPI backend.
# When it is unset (Streamlit Cloud, or just `streamlit run frontend/app.py`) the UI
# calls the pipeline directly, in-process: no second terminal needed.
API_URL = os.getenv("API_URL")


@st.cache_resource(show_spinner="Starting up: loading models and indexing the documents (first visit only)...")
def load_pipeline():
    from app.ingestion.pipeline import ensure_index
    from app.rag.pipeline import answer_question

    ensure_index()
    return answer_question


def ask(question: str, history: list[dict]) -> dict:
    if API_URL:
        response = requests.post(API_URL, json={"question": question, "history": history}, timeout=120)
        response.raise_for_status()
        return response.json()

    result = load_pipeline()(question, history=history)
    return {"answer": result["answer"], "citations": result["sources"], "abstained": result["abstained"]}


def show_citations(citations: list[dict]) -> None:
    if citations:
        with st.expander("Sources & Citations"):
            for cite in citations:
                st.write(f"- **Source:** {cite.get('source')} | **Section:** {cite.get('section')}")


st.set_page_config(page_title="ZX Bank AI Knowledge Assistant", layout="centered")
st.title("ZX Bank AI Knowledge Assistant")

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display previous chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        show_citations(message.get("citations", []))

# Chat input bar
if prompt := st.chat_input("Ask a question about ZX Bank..."):
    user_message = {"role": "user", "content": prompt}

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Searching knowledge base..."):
            try:
                data = ask(prompt, st.session_state.messages)  # sends past turns as history
            except Exception as e:
                st.error(f"Something went wrong: {e}")
            else:
                answer = data.get("answer", "No answer generated.")
                citations = data.get("citations", [])

                st.markdown(answer)
                show_citations(citations)

                # Update history
                st.session_state.messages.append(user_message)
                st.session_state.messages.append({"role": "assistant", "content": answer, "citations": citations})
