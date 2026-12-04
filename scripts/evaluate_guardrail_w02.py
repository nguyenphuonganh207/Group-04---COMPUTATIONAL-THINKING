import csv
import json
import statistics
import re
import time
from pathlib import Path

from guardrail import check_receipt

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "raw" / "box"
NEG_DIR = ROOT / "data" / "negative_samples"
OUT_DIR = ROOT / "output"
THRESHOLDS = range(3, 9)
DEFAULT_THRESHOLD = 5


def load_ocr(path):
    """Parse: x1,y1,x2,y2,x3,y3,x4,y4,text"""
    lines = []

    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        parts = raw.strip().split(",", 8)
        if len(parts) != 9:
            continue

        try:
            coords = [int(float(v.strip())) for v in parts[:8]]
        except ValueError:
            continue

        x1, y1, _, _, x3, y3, _, _ = coords
        text = parts[8].strip()

        if not text:
            continue

        lines.append({
            "text": text,
            "boxes": [{"bbox": [x1, y1, x3, y3]}],
            # Checker mặc định region thiếu là BODY.
            # Không tự suy đoán HEADER/BODY/FOOTER khi thiếu splitter.
        })

    return lines


def percentile(values, p):
    if not values:
        return 0
    values = sorted(values)
    index = min(len(values) - 1, max(0, round((len(values) - 1) * p)))
    return values[index]


def write_csv(path, rows):
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0].keys()), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


def main():
    OUT_DIR.mkdir(exist_ok=True)

    splits = json.loads(
        (ROOT / "data/splits/receipt_splits.json").read_text(encoding="utf-8")
    )
    ground_truth = json.loads(
        (ROOT / "data/splits/ground_truth.json").read_text(encoding="utf-8")
    )

    dev_ids = splits["dev"]
    missing_gt = [rid for rid in dev_ids if rid not in ground_truth]
    missing_raw = [rid for rid in dev_ids if not (RAW_DIR / f"{rid}.txt").exists()]

    if missing_gt or missing_raw:
        raise RuntimeError(
            f"Thiếu Ground Truth: {len(missing_gt)}, thiếu OCR: {len(missing_raw)}"
        )

    # Đọc OCR một lần, sau đó đánh giá nhiều threshold.
    dev_data = {}
    for rid in dev_ids:
        dev_data[rid] = load_ocr(RAW_DIR / f"{rid}.txt")

    negative_files = sorted(NEG_DIR.glob("neg_*.txt"))
    negative_data = {
        path.name: load_ocr(path) for path in negative_files
    }

    dev_rows = []
    threshold_rows = []
    negative_rows = []

    # Đánh giá Dev theo từng ngưỡng.
    for threshold in THRESHOLDS:
        accepted = 0
        rejected = 0
        runtimes = []

        for rid, lines in dev_data.items():
            start = time.perf_counter()
            result = check_receipt(lines, min_score=threshold)
            elapsed = time.perf_counter() - start
            runtimes.append(elapsed)

            accepted += int(result["is_receipt"])
            rejected += int(not result["is_receipt"])

            if threshold == DEFAULT_THRESHOLD:
                dev_rows.append({
                    "receipt_id": rid,
                    "ground_truth": "RECEIPT",
                    "predicted_receipt": result["is_receipt"],
                    "score": result["score"],
                    "threshold": threshold,
                    "reasons": " | ".join(result["reasons"]),
                    "runtime_ms": round(elapsed * 1000, 4),
                })

        total = len(dev_data)
        threshold_rows.append({
            "threshold": threshold,
            "dev_total": total,
            "accepted": accepted,
            "rejected": rejected,
            "recall_percent": round(accepted / total * 100, 2) if total else 0,
            "false_rejection_percent": round(rejected / total * 100, 2) if total else 0,
            "runtime_total_seconds": round(sum(runtimes), 4),
            "runtime_mean_ms": round(statistics.mean(runtimes) * 1000, 4),
            "runtime_median_ms": round(statistics.median(runtimes) * 1000, 4),
            "runtime_p95_ms": round(percentile(runtimes, 0.95) * 1000, 4),
        })

    # Negative samples được đánh giá độc lập.
    for threshold in THRESHOLDS:
        for filename, lines in negative_data.items():
            result = check_receipt(lines, min_score=threshold)
            negative_rows.append({
                "filename": filename,
                "expected": "REJECT",
                "threshold": threshold,
                "predicted_receipt": result["is_receipt"],
                "score": result["score"],
                "correct_rejection": not result["is_receipt"],
                "reasons": " | ".join(result["reasons"]),
            })

    write_csv(OUT_DIR / "guardrail_legacy_dev_results.csv", dev_rows)
    write_csv(OUT_DIR / "guardrail_legacy_dev_threshold_comparison.csv", threshold_rows)
    write_csv(OUT_DIR / "guardrail_legacy_negative_results.csv", negative_rows)

    # Tổng hợp kết quả negative theo threshold.
    negative_summary = []
    for threshold in THRESHOLDS:
        subset = [r for r in negative_rows if r["threshold"] == threshold]
        rejected = sum(r["correct_rejection"] for r in subset)
        negative_summary.append({
            "threshold": threshold,
            "negative_total": len(subset),
            "correctly_rejected": rejected,
            "negative_rejection_percent": (
                round(rejected / len(subset) * 100, 2) if subset else 0
            ),
        })

    with (OUT_DIR / "guardrail_legacy_metrics.json").open("w", encoding="utf-8") as f:
        json.dump({
            "dev_count": len(dev_data),
            "negative_count": len(negative_data),
            "default_threshold": DEFAULT_THRESHOLD,
            "dev_threshold_metrics": threshold_rows,
            "negative_threshold_metrics": negative_summary,
            "evaluation_note": (
                "Dev contains positive receipts only; recall and false rejection "
                "are measurable. Negative samples are a separate curated set. "
                "Do not interpret these as production accuracy."
            ),
        }, f, ensure_ascii=False, indent=2)

    report = [
        "# W02 - Receipt Guardrail Evaluation",
        "",
        f"- Dev receipts: {len(dev_data)}",
        f"- Curated negative samples: {len(negative_data)}",
        f"- Default threshold: {DEFAULT_THRESHOLD}",
        "",
        "## Dev threshold comparison",
        "",
        "| Threshold | Accepted | Rejected | Recall | Mean ms | P95 ms |",
        "|---:|---:|---:|---:|---:|---:|",
    ]

    for row in threshold_rows:
        report.append(
            f"| {row['threshold']} | {row['accepted']} | {row['rejected']} "
            f"| {row['recall_percent']}% | {row['runtime_mean_ms']} "
            f"| {row['runtime_p95_ms']} |"
        )

    report += [
        "",
        "## Negative sample rejection",
        "",
        "| Threshold | Correctly rejected | Total | Rejection rate |",
        "|---:|---:|---:|---:|",
    ]

    for row in negative_summary:
        report.append(
            f"| {row['threshold']} | {row['correctly_rejected']} "
            f"| {row['negative_total']} | {row['negative_rejection_percent']}% |"
        )

    report += [
        "",
        "## Interpretation and limitations",
        "",
        "- Dev contains valid receipts only; use it to measure recall and false rejection.",
        "- Negative samples are curated examples, not a representative production sample.",
        "- Do not combine the two datasets to claim overall accuracy.",
        "- Runtime is measured for the Guardrail checker only, not the complete OCR pipeline.",
        "- OCR lines without a semantic region are treated as BODY, following the checker's default.",
        "- Threshold selection should consider both Dev recall and negative rejection.",
    ]

    (OUT_DIR / "guardrail_legacy_w02_report.md").write_text(
        "\n".join(report) + "\n", encoding="utf-8"
    )

    print("\n=== W02 GUARDRAIL EVALUATION ===")
    print(f"Dev receipts: {len(dev_data)}")
    print(f"Negative samples: {len(negative_data)}")
    print("\nThreshold comparison:")
    for row in threshold_rows:
        print(
            f"Threshold {row['threshold']}: "
            f"Recall {row['recall_percent']}%, "
            f"accepted {row['accepted']}/{row['dev_total']}, "
            f"mean {row['runtime_mean_ms']} ms, "
            f"P95 {row['runtime_p95_ms']} ms"
        )

    print("\nNegative rejection:")
    for row in negative_summary:
        print(
            f"Threshold {row['threshold']}: "
            f"{row['correctly_rejected']}/{row['negative_total']} "
            f"({row['negative_rejection_percent']}%)"
        )

    print("\nOutput files:")
    for name in [
        "guardrail_legacy_dev_results.csv",
        "guardrail_legacy_dev_threshold_comparison.csv",
        "guardrail_legacy_negative_results.csv",
        "guardrail_legacy_metrics.json",
        "guardrail_legacy_w02_report.md",
    ]:
        print(f"- output/{name}")


if __name__ == "__main__":
    main()
