# Smart Receipt Assistant

Turn receipt photos into answers about your spending.

Upload a receipt image, and the app reads it, extracts structured data, and lets you ask questions such as *"How much did I spend on shopping in total?"* or *"What did I buy at Best Buy?"*

**Live demo:** [YOUR-APP-NAME.streamlit.app](https://YOUR-APP-NAME.streamlit.app)
&nbsp;|&nbsp; **Source:** [GitHub](https://github.com/YOUR_USERNAME/smart-receipt-assistant)

> The first load may take a moment if the app was asleep. Sample receipts are preloaded, so you can try questions right away.

![App screenshot](docs/screenshot-main.png)

---

## Features

- **OCR + LLM extraction:** Tesseract reads the image, and Gemini converts the messy text into validated JSON (merchant, date, items, subtotal, total, category).
- **Agentic question answering:** a LangGraph agent routes each question to the right tool: exact math with pandas, or retrieval (RAG) over ChromaDB.
- **Self-check on extraction:** if the item prices don't add up to the subtotal, the receipt is flagged for review instead of being trusted silently.
- **Private sessions:** every visitor gets their own receipt store, so uploads are never shared between users.
- **Dashboard UI:** summary cards, a receipts table with item details, and spending charts.

---

## How it works

```mermaid
flowchart LR
    A["Receipt image"] --> B["Tesseract OCR"]
    B --> C["Gemini structured extraction"]
    C --> D{"Items add up to subtotal?"}
    D -->|yes| E[("ChromaDB embeddings")]
    D -->|no| F["Flag for review"]
    F --> E
    Q["User question"] --> R{"LangGraph router"}
    R -->|calculate| P["Query spec, then pandas"]
    R -->|search| S["Retrieve receipts, then Gemini answer"]
    E --> S
```

1. **OCR:** Tesseract reads the receipt (the image is upscaled and cleaned first to handle small or dotted fonts).
2. **Extraction:** Gemini returns a fixed schema (Pydantic structured output), so no fragile JSON parsing.
3. **Validation:** item prices are compared with the subtotal to catch misread digits.
4. **Storage:** each receipt is embedded and stored in ChromaDB (default MiniLM embeddings, run locally).
5. **Routing:** a LangGraph router decides between two paths:
   - **Calculate:** for totals, counts, averages and maximums. The LLM only produces a small query spec (operation, category, dates), and **pandas does the math**, so numbers are exact and never invented.
   - **Search:** for questions about specific purchases. The top receipts are retrieved from ChromaDB, and Gemini answers using *only* that context, saying "I don't know" when the answer isn't there.

---

## Tech stack

| Area | Tools |
|---|---|
| OCR | Tesseract, pytesseract, Pillow |
| LLM | Google Gemini API (structured output) |
| Agent | LangGraph |
| Retrieval | ChromaDB (RAG) |
| Data | pandas, Pydantic |
| Backend | FastAPI, Uvicorn |
| Interface | Streamlit |
| Hosting | Streamlit Community Cloud |

---

## Two ways to run it

The same pipeline in `app/` powers two interfaces:

| Version | Entry point | What it does |
|---|---|---|
| **1. REST API + client** (local) | `app/api.py` + `ui_api.py` | FastAPI exposes the pipeline as endpoints (`/upload`, `/ask`, `/receipts`, `/health`), and a Streamlit client calls it over HTTP. |
| **2. Standalone app** (live demo) | `streamlit_app.py` | Streamlit calls the pipeline functions directly. This is the version deployed online, because Streamlit Community Cloud runs a single process and can't host a separate API next to the UI. |

---

## Run it locally

### Prerequisites

- Python 3.11
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) installed (on Windows, use the UB Mannheim build, then set `TESSERACT_CMD` in `.env` if it isn't on your PATH)
- A [Gemini API key](https://aistudio.google.com/)

### Setup

```bash
git clone https://github.com/YOUR_USERNAME/smart-receipt-assistant.git
cd smart-receipt-assistant

python -m venv .venv
# Windows: .venv\Scripts\activate    |    macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
```

Create a `.env` file (see `.env.example`):

```
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
# Windows only, if Tesseract is not on PATH:
# TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

> Model names change over time. If you get a 404, check Google AI Studio for the current Flash model name.

### Build the demo data (optional)

Put clear, printed receipt images in `data/samples/` and run:

```bash
python -m scripts.build_samples
```

This runs OCR and extraction on each image and saves the result to `data/samples.json`, which the app preloads for every visitor.

### Run version 2 (standalone)

```bash
streamlit run streamlit_app.py
```

### Run version 1 (API + client)

Use two terminals, both with the virtual environment active:

```bash
uvicorn app.api:app
```
```bash
streamlit run ui_api.py
```

Interactive API docs are available at <http://localhost:8000/docs>.

![API docs](docs/screenshot-api.png)

---

## Example questions

| Question | Route |
|---|---|
| How much did I spend on shopping in total? | Calculate |
| What was my total spending in November 2024? | Calculate (date filter) |
| What did I buy at Best Buy? | Search (RAG) |
| What did I buy at the pharmacy? | Search, answers "I don't know" when no receipt matches |

---

## Project structure

```
smart-receipt-assistant/
├── app/
│   ├── config.py        # settings and limits
│   ├── models.py        # Pydantic schemas
│   ├── llm.py           # Gemini wrapper
│   ├── pipeline.py      # OCR, then structured extraction and validation
│   ├── store.py         # per-session receipts and ChromaDB
│   ├── agent.py         # LangGraph: router, calculate, search
│   └── api.py           # FastAPI endpoints
├── scripts/
│   └── build_samples.py # pre-extracts demo receipts
├── data/
│   └── samples.json     # preloaded demo data
├── .streamlit/config.toml
├── streamlit_app.py     # live version (calls the pipeline directly)
├── ui_api.py            # version that talks to the FastAPI service
├── ui_theme.py          # shared design for both interfaces
├── packages.txt         # system packages for Streamlit Cloud (tesseract-ocr)
└── requirements.txt
```

---

## Results

Tested on **5 sample receipts** (clear, printed, English):

- Correct **total** extracted on **5 of 5** receipts.
- The validation check flagged **1** receipt(s) where an item price was misread by OCR.

These are small-sample results from a demo project, not a benchmark.

---

## Limitations

- Works best on **clear, flat, printed, English** receipts. Dotted or dot-matrix fonts and wrinkled photos can cause misread digits (the validation flag exists for this reason).
- Data is kept **in memory** and is not saved between restarts.
- The demo limits uploads per session to protect the API quota.
- Receipt categories are assigned by the LLM and can be debatable (for example, a general store).

## Ideas for next steps

- Persistent storage with a database
- Multi-currency and multi-language receipts
- A vision-model fallback for receipts where OCR fails
- CSV export and monthly budget alerts

---

## Privacy note

Don't upload receipts that contain personal or payment details. The demo keeps uploads in memory only, scoped to your browser session, but images are sent to the Gemini API for extraction.

---

## Author

**Reem Hafez**, AI Engineer
[LinkedIn](https://www.linkedin.com/in/reem-hafez-2150b524b)