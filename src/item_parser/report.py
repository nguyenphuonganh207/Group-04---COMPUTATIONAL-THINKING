"""Evaluation report (W2-06): gathers the item metrics of many receipts.

Usage (from the project root):
    python -m src.item_parser.report --truth truth.json --predictions output/

truth.json maps receipt_id to the list of real items. The predictions folder
holds one pipeline record per receipt, named <receipt_id>.json.
"""
import argparse
import json
from pathlib import Path

from .evaluation import (
    evaluate_fields,
    evaluate_items,
    tamper_detection,
    validation_pass_counts,
)


def _candidates(totals: dict) -> list:
    """Candidate totals with extracted_total first (same rule as check_arithmetic)."""
    candidates = [
        c
        for c in (totals.get("total_candidates") or [])
        if isinstance(c, int) and not isinstance(c, bool)
    ]
    extracted = totals.get("extracted_total")
    if extracted is not None and extracted not in candidates:
        candidates.insert(0, extracted)
    return candidates

def evaluate_dataset(truth: dict, predictions: dict, delta: int = 100) -> dict:
    """Evaluate many receipts. Returns counts that the report turns into ratios.

    truth: {receipt_id: [real items]}.
    predictions: {receipt_id: pipeline record with items, totals, validation}.
    A receipt is "correct" when its items match the real items exactly.
    """
    items = {"true_positives": 0, "predicted": 0, "truth": 0}
    fields = {"truth": 0, "name_matched": 0, "quantity_correct": 0, "price_correct": 0}
    correct_results = []
    error_flagged = {"receipts": 0, "flagged": 0}
    tamper = {"tested": 0, "detected": 0}
    errors = []
    missing = []

    for receipt_id in sorted(truth):
        truth_items = truth[receipt_id]
        record = predictions.get(receipt_id)
        if record is None:
            missing.append(receipt_id)
        predicted_items = (record or {}).get("items") or []

        result = evaluate_items(predicted_items, truth_items)
        for key in items:
            items[key] += result[key]
        for key, value in evaluate_fields(predicted_items, truth_items).items():
            fields[key] += value

        if record is None:
            continue  # nothing to validate without a prediction

        status = (record.get("validation") or {}).get("status")
        if not result["extra"] and not result["missed"]:
            correct_results.append({"validation": {"status": status}})
            totals = record.get("totals") or {}
            detection = tamper_detection(
                predicted_items,
                totals.get("tax") or 0,
                totals.get("discount") or 0,
                totals.get("rounding") or 0,
                _candidates(totals),
                delta,
            )
            tamper["tested"] += detection["tested"]
            tamper["detected"] += detection["detected"]
        else:
            error_flagged["receipts"] += 1
            if status == "NEEDS_REVIEW":
                error_flagged["flagged"] += 1
            errors.append(
                {
                    "receipt_id": receipt_id,
                    "status": status,
                    "extra": result["extra"],
                    "missed": result["missed"],
                }
            )

    return {
        "receipts": len(truth),
        "items": items,
        "fields": fields,
        "validation_pass": validation_pass_counts(correct_results),
        "error_flagged": error_flagged,
        "tamper": tamper,
        "delta": delta,
        "errors": errors,
        "missing_predictions": missing,
    }

def _safe_ratio(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0

def _fraction(numerator: int, denominator: int) -> str:
    if denominator == 0:
        return "n/a (0/0)"
    return f"{numerator}/{denominator} = {numerator / denominator:.1%}"

def _describe(key: tuple) -> str:
    name, quantity, amount = key
    return f"{name} x{quantity} = {amount / 100:.2f}"


def format_report(summary: dict) -> str:
    """Render the summary as a Markdown table with numerator/denominator."""
    items = summary["items"]
    fields = summary["fields"]
    passed = summary["validation_pass"]
    flagged = summary["error_flagged"]
    tamper = summary["tamper"]

    precision = _safe_ratio(items["true_positives"], items["predicted"])
    recall = _safe_ratio(items["true_positives"], items["truth"])
    f1 = _safe_ratio(2 * precision * recall, precision + recall)

    rows = [
        ("Receipts evaluated", str(summary["receipts"])),
        ("Item precision", _fraction(items["true_positives"], items["predicted"])),
        ("Item recall", _fraction(items["true_positives"], items["truth"])),
        ("Item F1", f"{f1:.1%}"),
        ("Name accuracy", _fraction(fields["name_matched"], fields["truth"])),
        (
            "Quantity accuracy (items with name found)",
            _fraction(fields["quantity_correct"], fields["name_matched"]),
        ),
        (
            "Price accuracy (items with name found)",
            _fraction(fields["price_correct"], fields["name_matched"]),
        ),
        (
            "Correct receipts passing the arithmetic check",
            _fraction(passed["passed"], passed["receipts"]),
        ),
        (
            f"Price changes detected (+{summary['delta'] / 100:.2f} per item)",
            _fraction(tamper["detected"], tamper["tested"]),
        ),
        (
            "Receipts with item errors flagged NEEDS_REVIEW",
            _fraction(flagged["flagged"], flagged["receipts"]),
        ),
    ]

    lines = ["# Item parser evaluation", "", "| Metric | Result |", "|---|---|"]
    lines += [f"| {metric} | {result} |" for metric, result in rows]

    if summary["errors"]:
        lines += ["", "## Receipts with item errors"]
        for error in summary["errors"]:
            lines.append(f"- {error['receipt_id']} (status {error['status']})")
            for key in error["extra"]:
                lines.append(f"  - extra (read but not real): {_describe(key)}")
            for key in error["missed"]:
                lines.append(f"  - missed (real but not read): {_describe(key)}")

    if summary["missing_predictions"]:
        lines += ["", "## Receipts without a prediction file"]
        lines += [f"- {receipt_id}" for receipt_id in summary["missing_predictions"]]

    return "\n".join(lines) + "\n"

def load_json(path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def load_predictions(directory) -> dict:
    """Read every <receipt_id>.json record in a folder."""
    return {p.stem: load_json(p) for p in sorted(Path(directory).glob("*.json"))}

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Item parser evaluation report")
    parser.add_argument("--truth", required=True, help="JSON file: receipt_id -> real items")
    parser.add_argument("--predictions", required=True, help="folder of <receipt_id>.json records")
    parser.add_argument("--delta", type=int, default=100,
                        help="price change used for tamper detection (smallest unit)")
    parser.add_argument("-o", "--output", help="also write the report to this file")
    args = parser.parse_args(argv)

    summary = evaluate_dataset(
        load_json(args.truth), load_predictions(args.predictions), args.delta
    )
    report = format_report(summary)
    print(report)
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())