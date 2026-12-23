import json
from collections import OrderedDict
from functools import lru_cache

import chromadb

from . import config

_chroma = chromadb.Client()                    # in-memory
_sessions: "OrderedDict[str, SessionStore]" = OrderedDict()


@lru_cache(maxsize=1)
def _load_samples() -> list:
    if not config.SAMPLES_FILE.exists():
        return []
    return json.loads(config.SAMPLES_FILE.read_text(encoding="utf-8"))


def receipt_to_text(r: dict) -> str:
    items = ", ".join(i["name"] for i in r["items"]) or "no items listed"
    return f"{r['merchant']} on {r['date']} ({r['category']}): {items}. Total: {r['total']}"


class SessionStore:
    def __init__(self, session_id: str):
        self.receipts: list[dict] = []
        self.uploads = 0
        self.collection = _chroma.get_or_create_collection(f"r_{session_id}")

    def add(self, receipt: dict):
        idx = len(self.receipts)
        self.receipts.append(receipt)
        self.collection.add(ids=[f"doc{idx}"], documents=[receipt_to_text(receipt)])

    def search(self, query: str, k: int = 3) -> list[str]:
        n = len(self.receipts)
        if n == 0:
            return []
        res = self.collection.query(query_texts=[query], n_results=min(k, n))
        return res["documents"][0]


def get_store(session_id: str) -> SessionStore:
    if session_id in _sessions:
        _sessions.move_to_end(session_id)
        return _sessions[session_id]

    store = SessionStore(session_id)
    for r in _load_samples():                  
        store.add(r)
    _sessions[session_id] = store

    while len(_sessions) > config.MAX_SESSIONS:  
        old_id, _ = _sessions.popitem(last=False)
        _chroma.delete_collection(f"r_{old_id}")
    return store