import os
import tempfile
import uuid
from pathlib import Path

import streamlit as st

from app import config
from app.agent import answer_question
from app.pipeline import extract_receipt
from app.store import get_store
import ui_theme as ui

st.set_page_config(page_title="Smart Receipt Assistant", page_icon="🧾", layout="wide")
ui.apply_theme()

if "sid" not in st.session_state:
    st.session_state.sid = uuid.uuid4().hex
sid = st.session_state.sid
store = get_store(sid)

SUGGESTIONS = [
    "How much did I spend on shopping in total?",
    "What did I buy at Best Buy?",
    "What was my total spending in November 2024?",
]


def handle_upload(f):
    data = f.getvalue()
    suffix = Path(f.name).suffix.lower()
    if store.uploads >= config.MAX_UPLOADS_PER_SESSION:
        return None, "Upload limit reached for this demo session."
    if len(data) > config.MAX_UPLOAD_MB * 1024 * 1024:
        return None, f"File is larger than {config.MAX_UPLOAD_MB} MB."
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(data)
        path = tmp.name
    try:
        receipt = extract_receipt(path)
        store.add(receipt)
        store.uploads += 1
        return receipt, None
    except ValueError as e:
        return None, str(e)
    except Exception:
        return None, "Extraction failed. Please try another image."
    finally:
        os.unlink(path)


ui.render_upload(handle_upload)          # runs first, so new receipts show in the cards below

ui.hero(
    "Smart Receipt Assistant",
    "Turn receipt photos into answers about your spending.",
    ["Live Demo Version"],
)
ui.kpi_cards(store.receipts)

tab_chat, tab_receipts, tab_insights = st.tabs(["💬 Ask", "🧾 Receipts", "📊 Insights"])
with tab_chat:
    ui.render_chat(lambda q: answer_question(sid, q), SUGGESTIONS)
with tab_receipts:
    ui.render_receipts_tab(store.receipts)
with tab_insights:
    ui.render_insights_tab(store.receipts)