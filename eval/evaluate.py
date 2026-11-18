import argparse
import csv
import json
import re
from pathlib import Path

norm = lambda s: re.sub(r"\s+", " ", str(s or "")).strip().upper()


def token_overlap(a: str, b: str) -> float:
    ta = set(re.findall(r"[A-Z0-9]{2,}", norm(a)))
    tb = set(re.findall(r"[A-Z0-9]{2,}", norm(b)))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / max(len(ta), len(tb))


def load_item_benchmark(items_gt_file: Path, split: str) -> dict:
    if not items_gt_file or not items_gt_file.exists():
        return {}
    by_receipt = {}
    with items_gt_file.open("r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row.get("split") == split and row.get("coicop_label") and row["coicop_label"] != "Other":
                by_receipt.setdefault(row["receipt_id"], []).append(row)
    return by_receipt


def evaluate_negative_samples(neg_manifest: Path, neg_pred_dir: Path) -> str:
    if not neg_manifest.exists() or not neg_pred_dir.exists():
        return ""
    with neg_manifest.open("r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return ""

    evaluated = 0
    rejected_ok = 0
    for r in rows:
        sid = Path(r.get("sample_id") or r.get("filename") or "").stem
        p_file = neg_pred_dir / f"{sid}.json"
        if not p_file.exists():
            continue
        evaluated += 1
        pred = json.loads(p_file.read_text(encoding="utf-8"))
        g_ok = (pred.get("guardrail") or {}).get("is_receipt") is False
        v_ok = str((pred.get("validation") or {}).get("status", "")).strip().upper() == "REJECTED"
        if g_ok or v_ok:
            rejected_ok += 1

    if evaluated == 0:
        return ""
    pct = round(rejected_ok / evaluated * 100, 1)
    return f"| Guardrail: Chặn đúng mẫu âm (Negative) | {rejected_ok}/{evaluated} ({pct}%) | Trên bộ negative_samples |"


def evaluate(gt_file: Path, pred_dir: Path, split: str = "dev", items_gt_file: Path = None, report_dir: Path = Path("eval/reports")):
    report_dir.mkdir(parents=True, exist_ok=True)
    gt_data = {
        k: v
        for k, v in json.loads(gt_file.read_text(encoding="utf-8")).items()
        if v.get("split") == split
    }
    item_bench = load_item_benchmark(items_gt_file, split)

    ok = {"store": 0, "date": 0, "total": 0}
    evaluated = 0
    rejected = 0
    review_cnt = 0

    cat_matched = 0
    cat_total = 0
    other_pred_cnt = 0
    all_pred_items = 0

    errors = []

    for rid, gt in sorted(gt_data.items()):
        p_file = pred_dir / f"{rid}.json"
        if not p_file.exists():
            continue
        evaluated += 1
        pred = json.loads(p_file.read_text(encoding="utf-8"))

        guardrail = pred.get("guardrail") or {}
        validation = pred.get("validation") or {}
        status = str(validation.get("status", "")).strip().upper()

        if guardrail.get("is_receipt") is False or status == "REJECTED":
            rejected += 1
            errors.append({
                "receipt_id": rid,
                "metric": "guardrail",
                "expected": "ACCEPTED_RECEIPT",
                "predicted": "REJECTED",
                "detail": "; ".join(guardrail.get("reasons", [])),
            })
            continue

        if status in {"NEEDS_REVIEW", "REVIEW"}:
            review_cnt += 1

        totals = pred.get("totals") or {}
        p_total = totals.get("extracted_total")

        # 1. Đánh giá store, date, extracted_total (trên các hóa đơn qua Guardrail)
        store_ok = norm(pred.get("store")) == norm(gt.get("store")) and bool(gt.get("store"))
        date_ok = norm(pred.get("date")) == norm(gt.get("date")) and bool(gt.get("date"))
        total_ok = p_total is not None and p_total == gt.get("total")

        ok["store"] += int(store_ok)
        ok["date"] += int(date_ok)
        ok["total"] += int(total_ok)

        if not store_ok:
            errors.append({"receipt_id": rid, "metric": "store", "expected": gt.get("store"), "predicted": pred.get("store"), "detail": status})
        if not date_ok:
            errors.append({"receipt_id": rid, "metric": "date", "expected": gt.get("date"), "predicted": pred.get("date"), "detail": status})
        if not total_ok:
            errors.append({"receipt_id": rid, "metric": "total", "expected": gt.get("total"), "predicted": p_total, "detail": status})

        # 2. Đánh giá phân loại COICOP & tỷ lệ Other trên các item benchmark
        pred_items = pred.get("items") or []
        all_pred_items += len(pred_items)
        other_pred_cnt += sum(1 for it in pred_items if str(it.get("category", "")).lower() == "other")

        for b_item in item_bench.get(rid, []):
            best_match = None
            best_score = 0.0
            for p_it in pred_items:
                sc = token_overlap(b_item["raw_line"], p_it.get("name", ""))
                if sc > best_score:
                    best_score = sc
                    best_match = p_it
            if best_match and best_score >= 0.35:
                cat_total += 1
                p_cat = str(best_match.get("category", "")).strip()
                g_cat = str(b_item["coicop_label"]).strip()
                if p_cat == g_cat:
                    cat_matched += 1
                else:
                    errors.append({
                        "receipt_id": rid,
                        "metric": "coicop_category",
                        "expected": f"{g_cat} ({b_item['raw_line']})",
                        "predicted": f"{p_cat} ({best_match.get('name')})",
                        "detail": f"conf={best_match.get('confidence')}",
                    })

    # Lưu danh sách receipt lỗi
    err_file = report_dir / f"error_receipts_{split}.csv"
    with err_file.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["receipt_id", "metric", "expected", "predicted", "detail"])
        w.writeheader()
        w.writerows(errors)

    # Tạo bảng tổng hợp chuẩn Slide (Tử/Mẫu + %)
    accepted = evaluated - rejected
    fmt = lambda num, den: f"{num}/{den} ({round(num / max(den, 1) * 100, 1)}%)"

    summary_lines = [
        f"### Bảng kết quả đánh giá tập `{split}` (Đã chạy: {evaluated}/{len(gt_data)} | Qua Guardrail: {accepted})",
        "",
        "| Chỉ số (Metric) | Kết quả (Tử/Mẫu & %) | Ghi chú |",
        "| :--- | :--- | :--- |",
        f"| Exact Match: Store | {fmt(ok['store'], accepted)} | Trên {accepted} đơn qua Guardrail (Toàn tập: {fmt(ok['store'], evaluated)}) |",
        f"| Exact Match: Date | {fmt(ok['date'], accepted)} | Trên {accepted} đơn qua Guardrail (Toàn tập: {fmt(ok['date'], evaluated)}) |",
        f"| Exact Match: Extracted Total | {fmt(ok['total'], accepted)} | Trên {accepted} đơn qua Guardrail (Toàn tập: {fmt(ok['total'], evaluated)}) |",
        f"| Guardrail: Bị từ chối (Rejected) | {fmt(rejected, evaluated)} | Bị chặn ở bước kiểm tra hóa đơn (bypass trích xuất) |",
        f"| Validation: Cần kiểm tra (`NEEDS_REVIEW`) | {fmt(review_cnt, evaluated)} | Lệch số học hoặc cảnh báo (Qua Guardrail: {fmt(review_cnt, accepted)}) |",
        f"| Tỷ lệ Fallback (`Other`) | {fmt(other_pred_cnt, all_pred_items)} | Mục tiêu nhóm: < 15% |",
    ]
    if cat_total > 0:
        summary_lines.append(f"| COICOP Category Accuracy | {fmt(cat_matched, cat_total)} | Đối chiếu trên benchmark đã gán nhãn |")

    summary_lines.extend([
        "",
        f"> **Quy ước mẫu số:** Các chỉ số `Store`, `Date`, `Extracted Total` lấy mẫu số là **{accepted}** hóa đơn vượt qua Guardrail (`status != \"REJECTED\"`) để phản ánh đúng độ chính xác của module trích xuất; tỷ lệ tính trên toàn bộ **{evaluated}** hóa đơn (`End-to-End`) được ghi kèm trong cột Ghi chú.",
    ])

    md_file = report_dir / f"eval_summary_{split}.md"
    md_file.write_text("\n".join(summary_lines), encoding="utf-8")

    print("\n".join(summary_lines))
    print(f"\nĐã lưu danh sách {len(errors)} lỗi tại: {err_file}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", type=Path, default=Path("data/splits/ground_truth.json"))
    ap.add_argument("--items-gt", type=Path, default=Path("data/benchmark/items_240_master_labeled.csv"))
    ap.add_argument("--pred-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--split", default="dev")
    ap.add_argument("--mock", action="store_true")
    args = ap.parse_args()

    if args.mock:
        Path("_mock/preds").mkdir(parents=True, exist_ok=True)
        gt_m = Path("_mock/gt.json")
        gt_m.write_text(json.dumps({"X51005442361": {"split": "dev", "store": "F&P PHARMACY", "date": "03/04/18", "total": 3260}}), encoding="utf-8")
        Path("_mock/preds/X51005442361.json").write_text(json.dumps({
            "receipt_id": "X51005442361",
            "guardrail": {"is_receipt": True, "score": 7, "reasons": []},
            "store": "F&P PHARMACY",
            "date": "03/04/18",
            "items": [{"name": "PARACETAMOL 500MG", "category": "06", "confidence": 0.9}],
            "totals": {"extracted_total": 3260, "calculated_total": 3260},
            "validation": {"status": "OK", "warnings": []},
        }), encoding="utf-8")
        evaluate(gt_m, Path("_mock/preds"), "dev")
    else:
        evaluate(args.gt, args.pred_dir, args.split, args.items_gt)