import html

import pandas as pd
import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, .stMarkdown, button, input, textarea { font-family: 'Inter', sans-serif; }
#MainMenu, footer { visibility: hidden; }
.block-container { padding-top: 1.6rem; max-width: 1150px; }

/* Hero banner */
.hero { background: linear-gradient(120deg, #0F172A 0%, #4F46E5 55%, #06B6D4 100%);
        border-radius: 22px; padding: 30px 34px; margin-bottom: 20px;
        box-shadow: 0 12px 32px rgba(79,70,229,.28); }
.hero-title { font-size: 2.1rem; font-weight: 800; color: #fff; line-height: 1.15; }
.hero-sub { color: rgba(255,255,255,.85); margin-top: 8px; font-size: 1.02rem; }
.chip { display: inline-block; background: rgba(255,255,255,.15); color: #fff;
        border: 1px solid rgba(255,255,255,.3); border-radius: 999px;
        padding: 3px 12px; margin: 12px 8px 0 0; font-size: .78rem; font-weight: 600; }

/* KPI cards */
.kpi-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 18px; }
@media (max-width: 800px) { .kpi-grid { grid-template-columns: repeat(2, 1fr); } }
.kpi { background: #fff; border: 1px solid #E2E8F0; border-top: 4px solid #10B981;
       border-radius: 16px; padding: 16px 18px; box-shadow: 0 2px 10px rgba(15,23,42,.06); }
.kpi:nth-child(2) { border-top-color: #4F46E5; }
.kpi:nth-child(3) { border-top-color: #06B6D4; }
.kpi:nth-child(4) { border-top-color: #F59E0B; }
.kpi .label { font-size: .72rem; text-transform: uppercase; letter-spacing: .07em;
              color: #64748B; font-weight: 700; }
.kpi .value { font-size: 1.55rem; font-weight: 800; color: #0F172A; margin-top: 4px; }

/* Sidebar */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #0F172A 0%, #1E1B4B 100%); }
[data-testid="stSidebar"] * { color: #E2E8F0; }
[data-testid="stSidebar"] .side-title { font-size: 1.25rem; font-weight: 800; color: #fff; margin-bottom: 4px; }
[data-testid="stFileUploaderDropzone"] { background: rgba(255,255,255,.07);
        border: 1.5px dashed rgba(255,255,255,.35); border-radius: 14px; }
[data-testid="stFileUploaderDropzone"] button { background: rgba(255,255,255,.12);
        border: 1px solid rgba(255,255,255,.3); }
[data-testid="stSidebar"] .stButton button { background: #10B981; border: 0; border-radius: 10px;
        font-weight: 700; width: 100%; }
[data-testid="stSidebar"] .stButton button * { color: #06281F; }
[data-testid="stSidebar"] [data-testid="stAlert"] * { color: #0F172A; }

/* Main area */
.stTabs [data-baseweb="tab-list"] { gap: 6px; }
.stTabs [data-baseweb="tab"] { border-radius: 10px 10px 0 0; padding: 8px 18px; font-weight: 600; }
[data-testid="stChatMessage"] { background: #fff; border: 1px solid #E2E8F0;
        border-radius: 16px; padding: 12px 16px; }
[data-testid="stMain"] .stButton > button { border-radius: 999px; border: 1px solid #CBD5E1;
        background: #fff; font-weight: 600; font-size: .85rem; }
[data-testid="stMain"] .stButton > button:hover { border-color: #10B981; color: #047857; }
</style>
"""


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def hero(title, subtitle, chips):
    chips_html = "".join(f'<span class="chip">{html.escape(c)}</span>' for c in chips)
    st.markdown(
        f'<div class="hero"><div class="hero-title">{html.escape(title)}</div>'
        f'<div class="hero-sub">{html.escape(subtitle)}</div>{chips_html}</div>',
        unsafe_allow_html=True,
    )


def _money(x):
    return f"${x:,.2f}"


def kpi_cards(receipts):
    df = pd.DataFrame(receipts)
    if df.empty:
        total, count, top, avg = 0, 0, "-", 0
    else:
        total = df["total"].sum()
        count = len(df)
        top = df.groupby("category")["total"].sum().idxmax().title()
        avg = df["total"].mean()
    cards = [("Total spent", _money(total)), ("Receipts", str(count)),
             ("Top category", top), ("Avg. per receipt", _money(avg))]
    cards_html = "".join(
        f'<div class="kpi"><div class="label">{html.escape(l)}</div>'
        f'<div class="value">{html.escape(v)}</div></div>'
        for l, v in cards
    )
    st.markdown(f'<div class="kpi-grid">{cards_html}</div>', unsafe_allow_html=True)


def render_upload(handler):
    """handler(uploaded_file) -> (receipt_dict_or_None, error_message_or_None)"""
    with st.sidebar:
        st.markdown('<div class="side-title">🧾 Receipt Assistant</div>', unsafe_allow_html=True)
        st.caption("Add a receipt photo and ask questions about it.")
        f = st.file_uploader("Receipt image", type=["png", "jpg", "jpeg"],
                             label_visibility="collapsed")
        if f and st.button("Extract and save"):
            with st.spinner("Reading receipt..."):
                receipt, err = handler(f)
            if err:
                st.error(err)
            else:
                st.success(f"Saved: {receipt['merchant']}, total {receipt['total']}")
                if receipt.get("needs_review"):
                    st.warning("Item prices don't add up to the subtotal. Please check the extracted values.")
        st.divider()
        st.caption("Your uploads are private to this browser session.")


def render_chat(answer_fn, suggestions):
    st.session_state.setdefault("messages", [])

    st.caption("Try one of these:")
    cols = st.columns(len(suggestions))
    clicked = None
    for col, s in zip(cols, suggestions):
        if col.button(s, key=f"sug_{s}"):
            clicked = s

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.write(m["content"])

    typed = st.chat_input("Ask about your spending...")
    question = typed or clicked
    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    answer = answer_fn(question)
                except Exception:
                    answer = "Could not answer right now. Please try again."
            st.write(answer)
        st.session_state.messages.append({"role": "assistant", "content": answer})


def render_receipts_tab(receipts):
    if not receipts:
        st.info("No receipts yet. Upload one from the sidebar.")
        return
    df = pd.DataFrame(receipts)
    cols = [c for c in ["merchant", "date", "category", "total", "needs_review"] if c in df.columns]
    st.dataframe(df[cols], hide_index=True)

    st.markdown("##### Receipt details")
    labels = [f"{r['merchant']} · {r['date']} · ${r['total']:.2f}" for r in receipts]
    idx = st.selectbox("Choose a receipt", range(len(receipts)),
                       format_func=lambda i: labels[i], label_visibility="collapsed")
    items = receipts[idx].get("items", [])
    if items:
        st.dataframe(pd.DataFrame(items), hide_index=True)


def render_insights_tab(receipts):
    df = pd.DataFrame(receipts)
    if df.empty:
        st.info("Insights appear after you add receipts.")
        return
    st.markdown("##### Spending by category")
    st.bar_chart(df.groupby("category")["total"].sum().sort_values(ascending=False),
                 color="#4F46E5")
    st.markdown("##### Top merchants")
    st.bar_chart(df.groupby("merchant")["total"].sum().sort_values(ascending=False).head(5),
                 color="#06B6D4")