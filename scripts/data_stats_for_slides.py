import csv
import json
import re
from pathlib import Path

splits = json.loads(Path("data/splits/receipt_splits.json").read_text(encoding="utf-8"))
gt = json.loads(Path("data/splits/ground_truth.json").read_text(encoding="utf-8"))

with Path("data/benchmark/items_240_master.csv").open("r", encoding="utf-8-sig") as f:
    items = list(csv.DictReader(f))

dev_rids = set(splits["dev"])
test_rids = set(splits["test"])
dev_items = [r for r in items if r["split"] == "dev"]
test_items = [r for r in items if r["split"] == "test"]

# Đếm số ngày mơ hồ dạng dd/mm/yy hoặc mm/dd/yy (cả 2 số đầu <= 12)
ambig_dates = 0
for rid, info in gt.items():
    m = re.match(r"^(\d{1,2})[/-](\d{1,2})[/-]\d{2,4}$", str(info.get("date") or ""))
    if m and int(m.group(1)) <= 12 and int(m.group(2)) <= 12 and int(m.group(1)) != int(m.group(2)):
        ambig_dates += 1

totals = [v["total"] / 100 for v in gt.values() if v.get("total") is not None]

print("=== SỐ LIỆU TRUY VẾT CHO SLIDE DỮ LIỆU (W2-10) ===")
print(f"- Nguồn dữ liệu: SROIE Dataset (Seed cố định = {splits['seed']})")
print(f"- Tổng số hóa đơn đánh giá: {len(gt)} hóa đơn (dev: {len(dev_rids)}, test/held-out: {len(test_rids)})")
print(f"- Số hóa đơn có ngày mơ hồ (dd/mm vs mm/dd <= 12): {ambig_dates}/{len(gt)} ({round(ambig_dates/len(gt)*100, 1)}%)")
print(f"- Giá trị hóa đơn (RM): Thấp nhất = {min(totals):.2f} RM | Cao nhất = {max(totals):.2f} RM")
print(f"- Bộ Benchmark Item COICOP 2018: {len(items)} dòng (dev: {len(dev_items)}, test: {len(test_items)})")
print(f"- Số hóa đơn phủ bởi 240 item benchmark: {len({r['receipt_id'] for r in items})} hóa đơn")
print("- Phân công gán nhãn chéo: 80 items/người (Thư, Hân, Nguyên)")