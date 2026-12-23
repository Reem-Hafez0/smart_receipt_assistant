import pytesseract
from PIL import Image, ImageFilter

from . import config, llm
from .models import Receipt

if config.TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD


def run_ocr(path: str) -> str:
    with Image.open(path) as img:
        gray = img.convert("L")
        gray = gray.resize((gray.width * 2, gray.height * 2))   
        return pytesseract.image_to_string(gray, config="--psm 6")


def extract_receipt(path: str) -> dict:
    text = run_ocr(path)
    if len(text.strip()) < 10:
        raise ValueError("Could not read any text. Try a clearer, flatter photo.")

    prompt = (
        "Extract the receipt data from this OCR text. The OCR is imperfect: it may "
        "use commas instead of decimal points (5,98 means 5.98), insert stray spaces "
        "inside numbers ('$43 ,33' means 43.33), and garble a character or two.\n"
        "Rules:\n"
        "- 'total' is the final amount paid (the line labelled TOTAL), not the subtotal.\n"
        "- Each item's price is the line total shown on the right.\n"
        "- If one item price is unreadable, infer it only if the subtotal minus the "
        "other items gives a clear answer. Otherwise use 0.\n"
        "- 'subtotal' is the amount before tax; use 0 if it is not shown.\n"
        "- Do not invent values, merchants, dates or items.\n"
        "- Dates must be YYYY-MM-DD. If a field is missing, use an empty string or 0.\n"
        "- Choose the category that fits best: groceries, restaurant, transport, "
        "shopping, health, other.\n\nOCR TEXT:\n" + text
    )
    r = llm.generate(prompt, Receipt).model_dump()
    items_sum = round(sum(i["price"] for i in r["items"]), 2)
    r["needs_review"] = r["subtotal"] > 0 and abs(items_sum - r["subtotal"]) > 0.02
    return r