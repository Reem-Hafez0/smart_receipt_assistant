import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
TESSERACT_CMD = os.getenv("TESSERACT_CMD")      
API_URL = os.getenv("API_URL", "http://localhost:8000")

SAMPLES_FILE = ROOT / "data" / "samples.json"
SAMPLES_DIR = ROOT / "data" / "samples"

MAX_UPLOAD_MB = 5
MAX_UPLOADS_PER_SESSION = 10   
MAX_SESSIONS = 25              

try:
    import streamlit as st
    GEMINI_API_KEY = GEMINI_API_KEY or st.secrets.get("GEMINI_API_KEY")
except Exception:
    pass   # no secrets file locally, which is fine