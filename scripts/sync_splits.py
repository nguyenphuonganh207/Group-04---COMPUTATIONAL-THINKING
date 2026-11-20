import csv
import json
import shutil
from pathlib import Path

splits_nguyen_path = Path("data/splits/receipt_splits_nguyen.json")
splits_main_path = Path("data/splits/receipt_splits.json")
gt_path = Path("data/splits/ground_truth.json")
items_csv_path = Path("data/benchmark/items_240_master_labeled.csv")

if not splits_nguyen_path.exists():
    raise FileNotFoundError(f"Chưa có file {splits_nguyen_path}")

# 1. Sao lưu bộ 240/120 cũ trước khi ghi đè
backup_dir = Path("data/splits/_backup_360")
backup_dir.mkdir(parents=True, exist_ok=True)
shutil.copy2(splits_main_path, backup_dir / "receipt_splits.json")
shutil.copy2(gt_path, backup_dir / "ground_truth.json")

# 2. Đọc danh sách 120 dev / 80 test từ file của Nguyên
new_splits = json.loads(splits_nguyen_path.read_text(encoding="utf-8"))
dev_ids = new_splits.get("dev", [])
test_ids = new_splits.get("test", [])
assert len(set(dev_ids) & set(test_ids)) == 0, "Lỗi: dev và test có ID trùng nhau!"

# 3. Lọc và cập nhật lại trường "split" trong ground_truth.json
old_gt = json.loads(gt_path.read_text(encoding="utf-8"))
new_gt = {}
missing_ids = []

for split_name, id_list in [("dev", dev_ids), ("test", test_ids)]:
    for rid in id_list:
        if rid not in old_gt:
            missing_ids.append(rid)
            continue
        entry = dict(old_gt[rid])
        entry["split"] = split_name
        new_gt[rid] = entry

assert not missing_ids, f"Thiếu {len(missing_ids)} ID trong ground_truth.json: {missing_ids[:5]}"

# 4. Ghi đè 2 file chuẩn
splits_main_path.write_text(
    json.dumps({"dev": dev_ids, "test": test_ids}, indent=2, ensure_ascii=False) + "\n",
    encoding="utf-8",
)
gt_path.write_text(
    json.dumps(new_gt, indent=2, ensure_ascii=False) + "\n",
    encoding="utf-8",
)

print(f"[OK] receipt_splits.json: dev={len(dev_ids)}, test={len(test_ids)} (tổng={len(dev_ids) + len(test_ids)})")
print(f"[OK] ground_truth.json: tổng={len(new_gt)} bản ghi")

# 5. Kiểm tra độ khớp với file 240 item benchmark của Thư/Hân/Nguyên
if items_csv_path.exists():
    with items_csv_path.open("r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    outside = [r["receipt_id"] for r in rows if r["receipt_id"] not in new_gt]
    print(f"[INFO] Số item trong items_240_master_labeled.csv nằm ngoài bộ 200 đơn: {len(outside)}/{len(rows)}")
