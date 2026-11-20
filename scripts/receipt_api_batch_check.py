"""Exercise the receipt upload API against every available OCR box-text file."""

import csv
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient

from backend.app.main import app

RAW_DIR = ROOT / "raw" / "box"
OUT_FILE = ROOT / "output" / "receipt_api_batch_results.csv"


def _process_file(client: TestClient, path: Path) -> dict:
    started = time.perf_counter()
    try:
        response = client.post(
            "/api/receipts/parse",
            files=[("files", (path.name, path.read_bytes(), "text/plain"))],
        )
    except Exception as exc:
        return {
            "receipt_id": path.stem,
            "api_status": "PROCESSING_ERROR",
            "extraction_count": 0,
            "guardrail_status": "PROCESSING_ERROR",
            "processing_error": f"{type(exc).__name__}: {exc}",
            "processing_ms": round((time.perf_counter() - started) * 1000, 4),
        }

    elapsed_ms = round((time.perf_counter() - started) * 1000, 4)
    if not response.is_success:
        return {
            "receipt_id": path.stem,
            "api_status": response.status_code,
            "extraction_count": 0,
            "guardrail_status": "PROCESSING_ERROR",
            "processing_error": response.text[:1000],
            "processing_ms": elapsed_ms,
        }

    body = response.json()
    receipts = body.get("receipts", [])
    guardrail_results = body.get("guardrail_results", [])
    guardrail = guardrail_results[0] if guardrail_results else {}
    receipt = receipts[0] if receipts else {}
    return {
        "receipt_id": path.stem,
        "api_status": response.status_code,
        "extraction_count": len(receipts),
        "merchant": receipt.get("merchant", ""),
        "date": receipt.get("date", ""),
        "total": receipt.get("total", ""),
        "currency": receipt.get("currency", ""),
        "items": json.dumps(receipt.get("items", []), ensure_ascii=False),
        "guardrail_status": guardrail.get("status", "NO_RESULT"),
        "is_receipt": guardrail.get("is_receipt", ""),
        "score": guardrail.get("score", ""),
        "guardrail_reasons": "; ".join(guardrail.get("reasons", [])),
        "extraction_warnings": "; ".join(receipt.get("warnings", [])),
        "parse_errors": "; ".join(
            f"{issue.get('file', '')}: {issue.get('message', '')}"
            for issue in body.get("errors", [])
        ),
        "processing_error": "",
        "processing_ms": elapsed_ms,
    }


def main() -> None:
    files = sorted(RAW_DIR.glob("*.txt"))
    with TestClient(app) as client:
        rows = [_process_file(client, path) for path in files]

    fieldnames = [
        "receipt_id", "api_status", "extraction_count", "merchant", "date",
        "total", "currency", "items", "guardrail_status", "is_receipt",
        "score", "guardrail_reasons", "extraction_warnings", "parse_errors",
        "processing_error", "processing_ms",
    ]
    OUT_FILE.parent.mkdir(exist_ok=True)
    with OUT_FILE.open("w", newline="", encoding="utf-8-sig") as output:
        writer = csv.DictWriter(
            output, fieldnames=fieldnames, lineterminator="\n", extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(rows)

    guardrail_counts = {
        status: sum(row.get("guardrail_status") == status for row in rows)
        for status in ("ACCEPTED", "REJECTED", "NEEDS_REVIEW", "NOT_RUN", "PROCESSING_ERROR")
    }
    errors = [row for row in rows if row.get("api_status") != 200]
    runtimes = sorted(row["processing_ms"] for row in rows)
    p95_index = min(len(runtimes) - 1, round((len(runtimes) - 1) * 0.95)) if runtimes else 0

    print(f"OCR box-text receipts found: {len(files)}")
    print(f"Upload API responses: {len(rows) - len(errors)}/{len(files)} successful")
    print(f"Extraction returned at least one receipt: {sum(row.get('extraction_count', 0) > 0 for row in rows)}")
    for status, count in guardrail_counts.items():
        print(f"{status}: {count}")
    print(f"API processing errors: {len(errors)}")
    print(f"Mean per-file API time: {statistics.mean(runtimes) if runtimes else 0:.4f} ms")
    print(f"P95 per-file API time: {runtimes[p95_index] if runtimes else 0:.4f} ms")
    print(f"Per-receipt results: {OUT_FILE.relative_to(ROOT)}")
    print("Note: source files are existing OCR box-text outputs; image OCR is not run.")


if __name__ == "__main__":
    main()