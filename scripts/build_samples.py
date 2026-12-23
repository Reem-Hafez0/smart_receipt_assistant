import json

from app import config
from app.pipeline import extract_receipt


def main():
    files = sorted(
        p for p in config.SAMPLES_DIR.iterdir()
        if p.suffix.lower() in {".png", ".jpg", ".jpeg"}
    )
    results = []
    for p in files:
        try:
            r = extract_receipt(str(p))
            results.append(r)
            print(f"{p.name}: {r['merchant']} | {r['date']} | {r['category']} | total={r['total']} | review={r['needs_review']}")
        except Exception as e:
            print(f"{p.name}: FAILED - {e}")

    config.SAMPLES_FILE.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {len(results)} receipts to {config.SAMPLES_FILE}")


if __name__ == "__main__":
    main()