import uuid

import requests
import streamlit as st

from app import config
import ui_theme as ui

st.set_page_config(page_title="Smart Receipt Assistant", page_icon="🧾", layout="wide")
ui.apply_theme()

if "sid" not in st.session_state:
    st.session_state.sid = uuid.uuid4().hex
sid = st.session_state.sid

SUGGESTIONS = [
    "How much did I spend on shopping in total?",
    "What did I buy at Best Buy?",
    "What was my total spending in November 2024?",
]


def call_api(method, path, **kwargs):
    """Return (json, error_message)."""
    try:
        r = requests.request(method, f"{config.API_URL}{path}", timeout=90, **kwargs)
    except requests.RequestException as e:
        return None, f"Cannot reach the API: {e}"
    if r.ok:
        return r.json(), None
    try:
        return None, r.json().get("detail", r.text)
    except ValueError:
        return None, r.text


def handle_upload(f):
    return call_api(
        "POST", "/upload",
        data={"session_id": sid},
        files={"file": (f.name, f.getvalue(), f.type)},
    )


def api_answer(question):
    data, err = call_api("POST", "/ask", json={"session_id": sid, "question": question})
    return err if err else data["answer"]


ui.render_upload(handle_upload)          # runs first, so new receipts show in the cards below

receipts, err = call_api("GET", "/receipts", params={"session_id": sid})
if err:
    st.error(err)
    receipts = []

ui.hero(
    "Smart Receipt Assistant",
    "Turn receipt photos into answers about your spending.",
    ["API Local Version"],
)
ui.kpi_cards(receipts)

tab_chat, tab_receipts, tab_insights = st.tabs(["💬 Ask", "🧾 Receipts", "📊 Insights"])
with tab_chat:
    ui.render_chat(api_answer, SUGGESTIONS)
with tab_receipts:
    ui.render_receipts_tab(receipts)
with tab_insights:
    ui.render_insights_tab(receipts)