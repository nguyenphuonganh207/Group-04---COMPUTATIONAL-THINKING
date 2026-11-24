"""Run every available OCR box-text receipt through the full receipt API pipeline."""

import csv
import json
import statistics
import time
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.AddNewReceipt.parsers import decode_bytes_with_warning
from backend.app.main import app

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "raw" / "box"
OUT_FILE = ROOT / "output" / "full_pipeline_batch_results.csv"


def _process_file(client: TestClient, path: Path) -> dict:
    started = time.perf_counter()
    try:
        raw_text, decode_warning = decode_bytes_with_warning(path.read_bytes())
        response = client.post(
            "/api/receipts/analyze",
            json={
                "filename": path.name,
                "raw_text": raw_text,
                "auto_save": False,
            },
        )
    except Exception as exc:
        return {
            "receipt_id": path.stem,
            "api_status": "PROCESSING_ERROR",
            "pipeline_status": "PROCESSING_ERROR",
            "guardrail_status": "NO_RESULT",
            "processing_error": f"{type(exc).__name__}: {exc}",
            "processing_ms": round((time.perf_counter() - started) * 1000, 4),
        }

    elapsed_ms = round((time.perf_counter() - started) * 1000, 4)
    if not response.is_success:
        return {
            "receipt_id": path.stem,
            "api_status": response.status_code,
            "pipeline_status": "PROCESSING_ERROR",
            "guardrail_status": "NO_RESULT",
            "processing_error": response.text[:1000],
            "processing_ms": elapsed_ms,
        }

    body = response.json()
    record = body.get("record") or {}
    guardrail = record.get("guardrail") or {}
    validation = record.get("validation") or {}
    if not record:
        status = "PROCESSING_ERROR"
    elif decode_warning or validation.get("status") == "NEEDS_REVIEW" or validation.get("warnings"):
        status = "NEEDS_REVIEW"
    elif validation.get("status") == "REJECTED" or not guardrail.get("is_receipt", True):
        status = "REJECTED"
    else:
        status = "ACCEPTED"

    totals = record.get("totals") or {}
    items = record.get("items") or []
    has_extracted_fields = bool(
        record.get("store")
        or record.get("date")
        or items
        or totals.get("extracted_total") is not None
    )
    reasons = list(guardrail.get("reasons") or [])
    reasons.extend(validation.get("warnings") or [])
    return {
        "receipt_id": path.stem,
        "api_status": response.status_code,
        "pipeline_status": status,
        "guardrail_status": (
            "ACCEPTED" if guardrail.get("is_receipt") else "REJECTED"
        ) if "is_receipt" in guardrail else "NO_RESULT",
        "guardrail_score": guardrail.get("score", ""),
        "guardrail_reasons": "; ".join(guardrail.get("reasons") or []),
        "store": record.get("store", ""),
        "date": record.get("date", ""),
        "extracted_total": totals.get("extracted_total", ""),
        "item_count": len(items),
        "extraction_success": has_extracted_fields,
        "pipeline_warnings": "; ".join(reasons),
        "ocr_decode_warning": decode_warning or "",
        "processing_error": "",
        "record_json": json.dumps(record, ensure_ascii=False, separators=(",", ":")),
        "processing_ms": elapsed_ms,
    }


def main() -> None:
    files = sorted(RAW_DIR.glob("*.txt"))
    with TestClient(app) as client:
        rows = [_process_file(client, path) for path in files]

    fieldnames = [
        "receipt_id", "api_status", "pipeline_status", "guardrail_status",
        "guardrail_score", "guardrail_reasons", "store", "date",
        "extracted_total", "item_count", "extraction_success",
        "pipeline_warnings", "ocr_decode_warning", "processing_error",
        "record_json", "processing_ms",
    ]
    OUT_FILE.parent.mkdir(exist_ok=True)
    with OUT_FILE.open("w", newline="", encoding="utf-8-sig") as output:
        writer = csv.DictWriter(
            output, fieldnames=fieldnames, lineterminator="\n", extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(rows)

    counts = {
        status: sum(row.get("pipeline_status") == status for row in rows)
        for status in ("ACCEPTED", "REJECTED", "NEEDS_REVIEW", "PROCESSING_ERROR")
    }
    runtimes = sorted(row["processing_ms"] for row in rows)
    p95_index = min(len(runtimes) - 1, round((len(runtimes) - 1) * 0.95)) if runtimes else 0
    api_errors = sum(row.get("api_status") != 200 for row in rows)
    extraction_success = sum(bool(row.get("extraction_success")) for row in rows)

    print(f"OCR box-text receipts found: {len(files)}")
    print(f"Full-pipeline API responses: {len(rows) - api_errors}/{len(files)} successful")
    print(f"Extraction returned fields/items: {extraction_success}")
    for status, count in counts.items():
        print(f"{status}: {count}")
    print(f"API/processing errors: {api_errors + counts['PROCESSING_ERROR']}")
    print(f"Mean per-file pipeline time: {statistics.mean(runtimes) if runtimes else 0:.4f} ms")
    print(f"P95 per-file pipeline time: {runtimes[p95_index] if runtimes else 0:.4f} ms")
    print(f"Per-receipt results: {OUT_FILE.relative_to(ROOT)}")
    print("Note: inputs are existing OCR box-text outputs; original-image OCR is not run.")


if __name__ == "__main__":
    main()