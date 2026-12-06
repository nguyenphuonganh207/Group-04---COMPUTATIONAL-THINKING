"""Load and validate Nguyen's held-out receipt evaluation split."""

from __future__ import annotations

import json
from pathlib import Path


def load_nguyen_splits(root: Path) -> tuple[list[str], list[str]]:
    split_path = root / "data" / "splits" / "receipt_splits_nguyen.json"
    ground_truth_path = root / "data" / "splits" / "ground_truth.json"
    raw_dir = root / "raw" / "box"

    split_data = json.loads(split_path.read_text(encoding="utf-8"))
    dev_ids = split_data.get("dev")
    test_ids = split_data.get("test")
    if not isinstance(dev_ids, list) or not isinstance(test_ids, list):
        raise ValueError("Nguyen split must contain dev and test ID lists")
    if any(not isinstance(receipt_id, str) or not receipt_id for receipt_id in dev_ids + test_ids):
        raise ValueError("Split IDs must be non-empty strings")
    if len(dev_ids) != len(set(dev_ids)):
        raise ValueError("Duplicate receipt IDs found in Dev split")
    if len(test_ids) != len(set(test_ids)):
        raise ValueError("Duplicate receipt IDs found in Test split")

    overlap = set(dev_ids) & set(test_ids)
    if overlap:
        raise ValueError(f"Dev/Test leakage: overlapping IDs: {sorted(overlap)}")

    ground_truth = json.loads(ground_truth_path.read_text(encoding="utf-8"))
    missing_ground_truth = [
        receipt_id for receipt_id in dev_ids + test_ids
        if receipt_id not in ground_truth
    ]
    missing_ocr = [
        receipt_id for receipt_id in dev_ids + test_ids
        if not (raw_dir / f"{receipt_id}.txt").is_file()
    ]
    if missing_ground_truth or missing_ocr:
        raise ValueError(
            "Incomplete evaluation inputs: "
            f"{len(missing_ground_truth)} missing Ground Truth IDs, "
            f"{len(missing_ocr)} missing OCR files"
        )

    return dev_ids, test_ids