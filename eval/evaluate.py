import argparse, json, re
from pathlib import Path

norm = lambda s: re.sub(r"\s+", " ", str(s or "")).strip().upper()

def evaluate(gt_file: Path, pred_dir: Path, split: str = "dev"):
    gt_data = {k: v for k, v in json.loads(gt_file.read_text(encoding="utf-8")).items() if v["split"] == split}
    ok = {"store": 0, "date": 0, "total": 0}
    n = 0
    for rid, gt in gt_data.items():
        p_file = pred_dir / f"{rid}.json"
        if not p_file.exists():
            continue
        n += 1
        pred = json.loads(p_file.read_text(encoding="utf-8"))
        totals = pred.get("totals") or {}
        p_total = totals.get("extracted_total") if totals.get("extracted_total") is not None else totals.get("total")

        ok["store"] += int(norm(pred.get("store")) == norm(gt["store"]) and bool(gt["store"]))
        ok["date"]  += int(norm(pred.get("date")) == norm(gt["date"]) and bool(gt["date"]))
        ok["total"] += int(p_total is not None and p_total == gt["total"])

    denom = max(n, 1)
    report = {k: f"{v}/{n} ({round(v / denom * 100, 1)}%)" for k, v in ok.items()}
    print(json.dumps({"split": split, "evaluated": n, "exact_match": report}, indent=2))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", type=Path, default=Path("splits/ground_truth.json"))
    ap.add_argument("--pred-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--split", default="dev")
    ap.add_argument("--mock", action="store_true")
    args = ap.parse_args()

    if args.mock:
        Path("_mock/preds").mkdir(parents=True, exist_ok=True)
        gt_m = Path("_mock/gt.json")
        gt_m.write_text(json.dumps({"X51005442361": {"split": "dev", "store": "F&P PHARMACY", "date": "03/04/18", "total": 3260}}))
        Path("_mock/preds/X51005442361.json").write_text(json.dumps({
            "receipt_id": "X51005442361", "store": "F&P PHARMACY", "date": "03/04/18", "totals": {"extracted_total": 3260}
        }))
        evaluate(gt_m, Path("_mock/preds"), "dev")
    else:
        evaluate(args.gt, args.pred_dir, args.split)