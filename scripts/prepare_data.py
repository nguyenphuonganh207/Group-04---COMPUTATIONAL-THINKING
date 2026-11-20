import csv
import json
import random
import re
from pathlib import Path

RAW_BOX = Path("raw/box")
RAW_ENT = Path("raw/entities")
SPLITS_DIR = Path("data/splits")
BENCH_DIR = Path("data/benchmark")

SPLITS_DIR.mkdir(parents=True, exist_ok=True)
BENCH_DIR.mkdir(parents=True, exist_ok=True)

rng = random.Random(42)

# 1. Chọn 100 hóa đơn & chia cố định 70 dev / 30 test
valid_ids = sorted({p.stem for p in RAW_BOX.glob("*.txt")} & {p.stem for p in RAW_ENT.glob("*.txt")})
assert len(valid_ids) >= 100, f"Không tìm thấy đủ file trong raw/box và raw/entities (hiện có {len(valid_ids)} file)."

selected = rng.sample(valid_ids, 100)
dev_ids, test_ids = sorted(selected[:70]), sorted(selected[70:])
(SPLITS_DIR / "receipt_splits.json").write_text(
    json.dumps({"seed": 42, "dev": dev_ids, "test": test_ids}, indent=2),
    encoding="utf-8",
)

# 2. Xuất Ground Truth (store, date, total dạng số nguyên)
gt = {}
for split, ids in [("dev", dev_ids), ("test", test_ids)]:
    for rid in ids:
        d = json.loads((RAW_ENT / f"{rid}.txt").read_text(encoding="utf-8", errors="ignore"))
        num = re.sub(r"[^0-9.]", "", str(d.get("total", "")))
        gt[rid] = {
            "receipt_id": rid,
            "split": split,
            "store": d.get("company", "").strip() or None,
            "date": d.get("date", "").strip() or None,
            "total": int(round(float(num) * 100)) if num else None,
        }
(SPLITS_DIR / "ground_truth.json").write_text(
    json.dumps(gt, indent=2, ensure_ascii=False),
    encoding="utf-8",
)

# 3. Gom dòng từ box/ & lọc ứng viên item sạch
BAD_KW = re.compile(
    r"\b(TOTAL|SUBTOTAL|CASH|CHANGE|TENDER|GST|VAT|SST|TAX|ROUNDING|DISCOUNT|QTY|TEL|FAX|REG|NO\.|DATE|TIME|SDN|BHD|INV)\b",
    re.I,
)
pool = {"dev": [], "test": []}

for split, ids in [("dev", dev_ids), ("test", test_ids)]:
    for rid in ids:
        boxes = []
        for line in (RAW_BOX / f"{rid}.txt").read_text(encoding="utf-8", errors="ignore").splitlines():
            p = line.split(",", 8)
            if len(p) == 9 and all(x.strip().lstrip("-").isdigit() for x in p[:8]):
                c = list(map(int, p[:8]))
                boxes.append((min(c[0::2]), (min(c[1::2]) + max(c[1::2])) / 2, max(c[1::2]) - min(c[1::2]), p[8].strip()))
        boxes.sort(key=lambda x: x[1])
        lines = []
        for b in boxes:
            for l in lines:
                if abs(b[1] - l[0][1]) <= max(l[0][2] * 0.5, 5):
                    l.append(b)
                    break
            else:
                lines.append([b])
        for l in lines:
            txt = " ".join(x[3] for x in sorted(l, key=lambda x: x[0]))
            if not BAD_KW.search(txt) and sum(ch.isalpha() for ch in txt) >= 4 and re.search(r"\d+\.\d{2}$", txt):
                pool[split].append({"receipt_id": rid, "split": split, "raw_line": txt})

# 4. Bốc 160 dev + 80 test (tổng 240 items) & chia đều 80 item/người
rng.shuffle(pool["dev"])
rng.shuffle(pool["test"])
master = pool["dev"][:160] + pool["test"][:80]
for i, row in enumerate(master, 1):
    row["item_id"] = f"ITEM_{i:03d}"

with (BENCH_DIR / "items_240_master.csv").open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["item_id", "receipt_id", "split", "raw_line"])
    w.writeheader()
    w.writerows(master)

with (BENCH_DIR / "backup_candidates.csv").open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["receipt_id", "split", "raw_line"])
    w.writeheader()
    w.writerows(pool["dev"][160:200] + pool["test"][80:100])

for idx, name in enumerate(["Thu", "Han", "Nguyen"]):
    subset = master[idx::3]
    with (BENCH_DIR / f"assign_{name}_80.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["item_id", "receipt_id", "split", "raw_line", "coicop_label", "rationale"])
        w.writeheader()
        for r in subset:
            w.writerow({**r, "coicop_label": "", "rationale": ""})

print(f"Hoàn tất! Đã tạo data/splits/ (100 hóa đơn) và data/benchmark/ ({len(master)} items, mỗi người 80 items).")