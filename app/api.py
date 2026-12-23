import os
import re
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from . import config
from .agent import answer_question
from .models import AskRequest
from .pipeline import extract_receipt
from .store import get_store

app = FastAPI(title="Smart Receipt Assistant")

SESSION_RE = re.compile(r"^[a-zA-Z0-9]{8,40}$")
ALLOWED_SUFFIXES = {".png", ".jpg", ".jpeg"}


def _valid_session(session_id: str) -> str:
    if not SESSION_RE.match(session_id):
        raise HTTPException(status_code=400, detail="Invalid session id.")
    return session_id


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/receipts")
def list_receipts(session_id: str):
    return get_store(_valid_session(session_id)).receipts


@app.post("/upload")
def upload(session_id: str = Form(...), file: UploadFile = File(...)):
    store = get_store(_valid_session(session_id))
    if store.uploads >= config.MAX_UPLOADS_PER_SESSION:
        raise HTTPException(status_code=429, detail="Upload limit reached for this demo session.")

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=415, detail="Please upload a PNG or JPG image.")

    max_bytes = config.MAX_UPLOAD_MB * 1024 * 1024
    data = file.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File is larger than {config.MAX_UPLOAD_MB} MB.")

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(data)
        path = tmp.name
    try:
        receipt = extract_receipt(path)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception:
        raise HTTPException(status_code=502, detail="Extraction failed. Please try another image.")
    finally:
        os.unlink(path)

    store.add(receipt)
    store.uploads += 1
    return receipt


@app.post("/ask")
def ask(req: AskRequest):
    _valid_session(req.session_id)
    try:
        return {"answer": answer_question(req.session_id, req.question)}
    except Exception:
        raise HTTPException(status_code=502, detail="Could not answer right now. Please try again.")