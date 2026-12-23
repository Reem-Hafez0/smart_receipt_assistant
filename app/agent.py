from datetime import date
from typing import TypedDict

import pandas as pd
from langgraph.graph import END, START, StateGraph

from . import llm
from .models import CalcSpec, Route
from .store import get_store


class State(TypedDict):
    session_id: str
    question: str
    route: str
    answer: str


def router_node(state: State):
    prompt = (
        "Classify the question. 'calculate' = needs totals, counts, averages or "
        "maximums over many receipts. 'search' = asks about specific purchases, "
        "items or stores.\nQuestion: " + state["question"]
    )
    return {"route": llm.generate(prompt, Route).route}


def calculate_node(state: State):
    store = get_store(state["session_id"])
    prompt = (
        f"Today is {date.today().isoformat()}. Convert the question into a query spec. "
        "Dates are YYYY-MM-DD. Leave a filter empty if the question does not mention it.\n"
        "Question: " + state["question"]
    )
    spec = llm.generate(prompt, CalcSpec)

    df = pd.DataFrame(store.receipts)
    if df.empty:
        return {"answer": "There are no receipts yet."}
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    if spec.category:
        df = df[df["category"] == spec.category]
    if spec.merchant:
        df = df[df["merchant"].str.contains(spec.merchant, case=False, na=False)]
    if spec.start_date:
        df = df[df["date"] >= pd.to_datetime(spec.start_date, errors="coerce")]
    if spec.end_date:
        df = df[df["date"] <= pd.to_datetime(spec.end_date, errors="coerce")]

    if df.empty:
        return {"answer": "No receipts match that filter."}

    value = {
        "sum": df["total"].sum(),
        "count": df["total"].count(),
        "average": df["total"].mean(),
        "max": df["total"].max(),
    }[spec.operation]
    return {"answer": f"{spec.operation.capitalize()}: {value:.2f} (from {len(df)} receipts)"}


def search_node(state: State):
    store = get_store(state["session_id"])
    hits = store.search(state["question"])
    if not hits:
        return {"answer": "There are no receipts to search yet."}
    prompt = (
        "Answer the question using ONLY the receipts below. If the answer is not "
        "in them, say you don't know.\n\nReceipts:\n"
        + "\n".join(f"- {h}" for h in hits)
        + "\n\nQuestion: " + state["question"]
    )
    return {"answer": llm.generate(prompt)}


def build_graph():
    g = StateGraph(State)
    g.add_node("router", router_node)
    g.add_node("calculate", calculate_node)
    g.add_node("search", search_node)
    g.add_edge(START, "router")
    g.add_conditional_edges(
        "router", lambda s: s["route"], {"calculate": "calculate", "search": "search"}
    )
    g.add_edge("calculate", END)
    g.add_edge("search", END)
    return g.compile()


graph = build_graph()


def answer_question(session_id: str, question: str) -> str:
    result = graph.invoke({"session_id": session_id, "question": question})
    return result["answer"]