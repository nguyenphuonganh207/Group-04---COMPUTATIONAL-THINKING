"""W1-12: run the guardrail on every negative sample and write the results table.

Usage (from project root): PYTHONPATH=src python -m tests.run_negative_samples
Writes data/negative_samples/guardrail_results.csv and prints a Markdown table.
"""
import csv
from pathlib import Path

from guardrail import check_receipt
from tests.test_guardrail import NEG_DIR, _load_raw_ocr_as_lines


def main() -> None:
    with (NEG_DIR / "manifest.csv").open(encoding="utf-8-sig") as f:
        manifest = list(csv.DictReader(f))
    rows = []
    for m in manifest:
        res = check_receipt(_load_raw_ocr_as_lines(NEG_DIR / m["filename"]))
        rows.append({
            "filename": m["filename"],
            "expected": "REJECT",
            "is_receipt": res["is_receipt"],
            "score": res["score"],
            "result": "OK (rejected correctly)" if not res["is_receipt"] else "FAIL (leaked through)",
            "main_reason": res["reasons"][0] if res["reasons"] else "",
        })
    out = NEG_DIR / "guardrail_results.csv"
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print("| file | score | result | main reason |\n|---|---|---|---|")
    for r in rows:
        print(f"| {r['filename']} | {r['score']}/8 | {r['result']} | {r['main_reason']} |")
    ok = sum(r["result"].startswith("OK") for r in rows)
    print(f"\nRejected correctly: {ok}/{len(rows)}")


if __name__ == "__main__":
    main()
