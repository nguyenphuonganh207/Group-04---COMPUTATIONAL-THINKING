import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.evaluate import evaluate
VALID_COICOP = {
    "01", "02", "03", "04", "05", "06", "07",
    "08", "09", "10", "11", "12", "13", "Other"
}


def test_splits_no_leakage():
    splits = json.loads(Path("data/splits/receipt_splits.json").read_text(encoding="utf-8"))
    dev = set(splits["dev"])
    test = set(splits["test"])
    assert len(dev) == 240
    assert len(test) == 120
    assert dev.isdisjoint(test), "Phát hiện rò rỉ dữ liệu giữa tập dev và test!"


def test_ground_truth_matches_splits():
    splits = json.loads(Path("data/splits/receipt_splits.json").read_text(encoding="utf-8"))
    gt = json.loads(Path("data/splits/ground_truth.json").read_text(encoding="utf-8"))
    assert len(gt) == 360
    assert set(gt.keys()) == set(splits["dev"]) | set(splits["test"])


def test_benchmark_items_integrity():
    bench_path = Path("data/benchmark/items_240_master_labeled.csv")
    if not bench_path.exists():
        bench_path = Path("data/benchmark/items_240_master.csv")

    with bench_path.open("r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 240
    assert len({r["item_id"] for r in rows}) == 240
    assert sum(1 for r in rows if r["split"] == "dev") == 160
    assert sum(1 for r in rows if r["split"] == "test") == 80

    if "coicop_label" in rows[0]:
        for r in rows:
            assert r["coicop_label"] in VALID_COICOP, f"Nhãn không hợp lệ ở {r['item_id']}: {r['coicop_label']}"


def test_evaluate_pipeline_cases(tmp_path):
    gt_file = tmp_path / "gt.json"
    gt_file.write_text(json.dumps({
        "R1": {"split": "test", "store": "AEON", "date": "01/05/18", "total": 1500},
        "R2": {"split": "test", "store": "GUARDIAN", "date": "02/05/18", "total": 2000},
    }), encoding="utf-8")

    pred_dir = tmp_path / "preds"
    pred_dir.mkdir()
    # R1: Đúng hoàn toàn
    (pred_dir / "R1.json").write_text(json.dumps({
        "receipt_id": "R1",
        "guardrail": {"is_receipt": True},
        "store": "AEON",
        "date": "01/05/18",
        "items": [],
        "totals": {"extracted_total": 1500},
        "validation": {"status": "OK"},
    }), encoding="utf-8")
    # R2: Bị guardrail chặn nhầm (false reject)
    (pred_dir / "R2.json").write_text(json.dumps({
        "receipt_id": "R2",
        "guardrail": {"is_receipt": False, "reasons": ["missing_total"]},
        "validation": {"status": "REJECTED"},
    }), encoding="utf-8")

    report_dir = tmp_path / "reports"
    evaluate(gt_file, pred_dir, split="test", report_dir=report_dir)

    summary = (report_dir / "eval_summary_test.md").read_text(encoding="utf-8")
    assert "1/2 (50.0%)" in summary
    assert (report_dir / "error_receipts_test.csv").exists()