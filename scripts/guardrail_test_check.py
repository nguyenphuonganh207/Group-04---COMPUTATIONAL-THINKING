"""W02: Evaluate Nguyen's standalone receipt guardrail on Test receipts."""

import csv
import json
import statistics
import time
from pathlib import Path

from guardrail import check_receipt

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "raw" / "box"
SPLIT_FILE = ROOT / "data" / "splits" / "receipt_splits_nguyen.json"
OUT_DIR = ROOT / "output"


def load_ocr(path):
    lines = []
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        parts = raw.split(",", 8)
        if len(parts) != 9:
            continue
        try:
            coords = [float(x) for x in parts[:8]]
        except ValueError:
            continue

        x1, y1, _, _, x3, y3, _, _ = coords
        lines.append({
            "text": parts[8].strip(),
            "region": "BODY",
            "boxes": [{"bbox": [x1, y1, x3, y3]}],
        })
    return lines


def main():
    split_data = json.loads(SPLIT_FILE.read_text(encoding="utf-8"))
    test_ids = split_data["test"]
    OUT_DIR.mkdir(exist_ok=True)

    thresholds = range(3, 9)
    comparison = []
    all_results = []

    for threshold in thresholds:
        accepted = 0
        runtimes = []

        for receipt_id in test_ids:
            lines = load_ocr(RAW_DIR / f"{receipt_id}.txt")
            start = time.perf_counter()
            result = check_receipt(lines, min_score=threshold)
            runtimes.append((time.perf_counter() - start) * 1000)

            is_receipt = bool(result["is_receipt"])
            accepted += int(is_receipt)

            if threshold == 5:
                all_results.append({
                    "receipt_id": receipt_id,
                    "accepted": is_receipt,
                    "score": result.get("score", ""),
                    "reason": "; ".join(
                        reason.strip() for reason in result.get("reasons", [])
                        if reason.strip()
                    ),
                })

        ordered = sorted(runtimes)
        p95 = ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))]
        comparison.append({
            "threshold": threshold,
            "accepted": accepted,
            "total": len(test_ids),
            "recall_percent": round(accepted / len(test_ids) * 100, 2),
            "mean_runtime_ms": round(statistics.mean(runtimes), 4),
            "p95_runtime_ms": round(p95, 4),
        })

    with (OUT_DIR / "guardrail_test_threshold_comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=comparison[0].keys(), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(comparison)

    with (OUT_DIR / "guardrail_test_results.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=all_results[0].keys(), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(all_results)

    print(f"Test receipts: {len(test_ids)}")
    print("\nThreshold comparison:")
    for row in comparison:
        print(
            f"Threshold {row['threshold']}: "
            f"Recall {row['recall_percent']}%, "
            f"accepted {row['accepted']}/{row['total']}, "
            f"mean {row['mean_runtime_ms']} ms, "
            f"P95 {row['p95_runtime_ms']} ms"
        )

    print("\nOutput:")
    print("output/guardrail_test_threshold_comparison.csv")
    print("output/guardrail_test_results.csv")


if __name__ == "__main__":
    main()
