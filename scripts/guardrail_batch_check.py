"""Run the receipt guardrail on every available OCR box-text file."""

import csv
import math
import statistics
import time
from pathlib import Path

from guardrail import check_receipt

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "raw" / "box"
OUT_FILE = ROOT / "output" / "guardrail_batch_results.csv"


def load_ocr(path: Path) -> tuple[list[dict], list[str]]:
    lines = []
    errors = []

    try:
        raw_bytes = path.read_bytes()
    except OSError as exc:
        return lines, [f"Could not read OCR file: {exc}"]

    try:
        content = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        content = raw_bytes.decode("latin-1")
        errors.append(
            f"Invalid UTF-8 at byte {exc.start}; decoded with latin-1 fallback"
        )

    for line_number, raw in enumerate(content.splitlines(), start=1):
        if not raw.strip():
            continue

        parts = raw.split(",", 8)
        if len(parts) != 9:
            errors.append(f"line {line_number}: expected 8 coordinates and text")
            continue

        try:
            coordinates = [float(value.strip()) for value in parts[:8]]
        except ValueError:
            errors.append(f"line {line_number}: invalid coordinate")
            continue

        if not all(math.isfinite(value) for value in coordinates):
            errors.append(f"line {line_number}: non-finite coordinate")
            continue

        text = parts[8].strip()
        if not text:
            errors.append(f"line {line_number}: empty OCR text")
            continue

        xs = coordinates[0::2]
        ys = coordinates[1::2]
        lines.append({
            "text": text,
            "region": "BODY",
            "boxes": [{
                "bbox": [min(xs), min(ys), max(xs), max(ys)],
            }],
        })

    return lines, errors


def evaluate_file(path: Path) -> dict:
    started = time.perf_counter()
    lines, parse_errors = load_ocr(path)
    parsed_at = time.perf_counter()
    result = None
    processing_error = ""
    checker_ms = 0.0

    if not lines:
        processing_error = "No valid OCR lines available"
    else:
        checker_started = time.perf_counter()
        try:
            result = check_receipt(lines)
        except Exception as exc:
            processing_error = f"Guardrail error: {type(exc).__name__}: {exc}"
        checker_ms = (time.perf_counter() - checker_started) * 1000

    if processing_error:
        status = "PROCESSING_ERROR"
    elif parse_errors:
        status = "NEEDS_REVIEW"
    elif result["is_receipt"]:
        status = "ACCEPTED"
    else:
        status = "REJECTED"

    completed_at = time.perf_counter()
    reasons = result.get("reasons", []) if result else []
    return {
        "receipt_id": path.stem,
        "status": status,
        "is_receipt": result["is_receipt"] if result else "",
        "score": result["score"] if result else "",
        "lines_parsed": len(lines),
        "ocr_parse_errors": len(parse_errors),
        "reasons": "; ".join(reasons),
        "errors": "; ".join(parse_errors) or processing_error,
        "ocr_parse_ms": round((parsed_at - started) * 1000, 4),
        "guardrail_ms": round(checker_ms, 4),
        "total_ms": round((completed_at - started) * 1000, 4),
    }


def percentile(values: list[float], quantile: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = min(len(ordered) - 1, round((len(ordered) - 1) * quantile))
    return ordered[index]


def main() -> None:
    files = sorted(RAW_DIR.glob("*.txt"))
    rows = [evaluate_file(path) for path in files]
    OUT_FILE.parent.mkdir(exist_ok=True)

    fieldnames = [
        "receipt_id", "status", "is_receipt", "score", "lines_parsed",
        "ocr_parse_errors", "reasons", "errors", "ocr_parse_ms",
        "guardrail_ms", "total_ms",
    ]
    with OUT_FILE.open("w", newline="", encoding="utf-8-sig") as output:
        writer = csv.DictWriter(
            output, fieldnames=fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)

    counts = {status: sum(row["status"] == status for row in rows) for status in (
        "ACCEPTED", "REJECTED", "NEEDS_REVIEW", "PROCESSING_ERROR"
    )}
    runtimes = [row["total_ms"] for row in rows]
    mean_runtime = statistics.mean(runtimes) if runtimes else 0.0

    print(f"OCR box-text receipts found: {len(files)}")
    print(f"Completed: {len(rows) - counts['PROCESSING_ERROR']}/{len(files)}")
    print(f"Accepted: {counts['ACCEPTED']}")
    print(f"Rejected by Guardrail: {counts['REJECTED']}")
    print(f"Needs manual review: {counts['NEEDS_REVIEW']}")
    print(f"Processing errors: {counts['PROCESSING_ERROR']}")
    print(f"Mean parse + Guardrail time: {mean_runtime:.4f} ms")
    print(f"P95 parse + Guardrail time: {percentile(runtimes, 0.95):.4f} ms")
    print(f"Per-receipt results: {OUT_FILE.relative_to(ROOT)}")
    print("Note: inputs are existing OCR box-text outputs; OCR image recognition is not run.")


if __name__ == "__main__":
    main()