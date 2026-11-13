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

# 1. Chọn 360 hóa đơn cố định (240 dev / 120 test — tỷ lệ 2:1) để dư trên 240 item sạch
valid_ids = sorted({p.stem for p in RAW_BOX.glob("*.txt")} & {p.stem for p in RAW_ENT.glob("*.txt")})
assert len(valid_ids) >= 360, f"Thiếu file trong raw/box và raw/entities (hiện có {len(valid_ids)} file)."

selected = rng.sample(valid_ids, 360)
dev_ids, test_ids = sorted(selected[:240]), sorted(selected[240:])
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

# 3. Bộ lọc nhận diện vùng FOOTER và loại bỏ dòng không phải tên sản phẩm
FOOTER_START_KW = re.compile(
    r"\b(SUBTOTAL|SUB-TOTAL|SUB TOTAL|TOTAL|GRAND TOTAL|NETT TOTAL|AMOUNT DUE|BALANCE DUE|CASH|VISA|MASTERCARD|AMEX|DEBIT|CREDIT CARD|PAYMENT|PAID|CHANGE|TENDER|ROUND|ROUNDING|ROUND ADJ|GST SUMMARY|TAX SUMMARY)\b",
    re.I,
)

NON_ITEM_KW = re.compile(
    r"\b(TOTAL|SUBTOTAL|SUB-TOTAL|CASH|CHANGE|TENDER|VISA|MASTER|MASTERCARD|AMEX|DEBIT|CREDIT|PAYMENT|PAID|BALANCE|DUE|NETT|AMOUNT|AMT|GST|VAT|SST|TAX|ROUND|ROUNDING|ADJ|ADJUSTMENT|SERV|SERVICE|CHARGE|CHG|DISCOUNT|DISC|REBATE|PROMO|SAVINGS|VOUCHER|COUPON|POINTS|TEL|FAX|REG|DATE|SDN|BHD|INVOICE|RECEIPT|CASHIER|TERMINAL|APPROVAL|AUTH|BATCH|TRACE|EXEMPT|ZERO RATED|STANDARD RATED|UNIT PRICE|DESCRIPTION|EDC|ZRL|DPT)\b",
    re.I,
)

NOISE_WORDS = {"RM", "SR", "ZR", "ZRL", "TX", "SVC", "PCS", "PC", "QTY", "UNIT", "PACK", "PKT", "BOX", "BTL", "CAN", "SET", "NO", "X"}
PRICE_END_RE = re.compile(r"(?<!\d)\d{1,4}\s*[.,]\s*\d{2}\s*(?:\(?[A-Z]{1,3}\)?|\*)?$")
DATE_OR_TIME_RE = re.compile(r"(\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|\b\d{1,2}:\d{2}\b)")


def has_real_product_name(txt: str) -> bool:
    words = [w.upper() for w in re.findall(r"[A-Za-z]{3,}", txt)]
    meaningful = [w for w in words if w not in NOISE_WORDS]
    return len(meaningful) >= 1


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
                avg_y = sum(x[1] for x in l) / len(l)
                avg_h = sum(x[2] for x in l) / len(l)
                if abs(b[1] - avg_y) <= max(avg_h * 0.85, 12):
                    l.append(b)
                    break
            else:
                lines.append([b])

        in_body = False
        for l in lines:
            txt = " ".join(x[3] for x in sorted(l, key=lambda x: x[0])).strip()
            has_price = bool(PRICE_END_RE.search(txt))
            if in_body and FOOTER_START_KW.search(txt):
                break
            if NON_ITEM_KW.search(txt) or DATE_OR_TIME_RE.search(txt):
                continue
            if has_price and has_real_product_name(txt):
                in_body = True
                pool[split].append({"receipt_id": rid, "split": split, "raw_line": txt})

print(f"Item sạch có tên sản phẩm: dev={len(pool['dev'])}, test={len(pool['test'])}")
assert len(pool["dev"]) >= 160 and len(pool["test"]) >= 80

# 4. Bốc đúng 160 dev + 80 test = 240 items & chia đều 80 item/người
rng.shuffle(pool["dev"])
rng.shuffle(pool["test"])
master = pool["dev"][:160] + pool["test"][:80]
for i, row in enumerate(master, 1):
    row["item_id"] = f"ITEM_{i:03d}"

with (BENCH_DIR / "items_240_master.csv").open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["item_id", "receipt_id", "split", "raw_line"])
    w.writeheader()
    w.writerows(master)

backups = pool["dev"][160:210] + pool["test"][80:110]
with (BENCH_DIR / "backup_candidates.csv").open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["receipt_id", "split", "raw_line"])
    w.writeheader()
    w.writerows(backups)

for idx, name in enumerate(["Thu", "Han", "Nguyen"]):
    subset = master[idx::3]
    assert len(subset) == 80
    with (BENCH_DIR / f"assign_{name}_80.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["item_id", "receipt_id", "split", "raw_line", "coicop_label", "rationale"])
        w.writeheader()
        for r in subset:
            w.writerow({**r, "coicop_label": "", "rationale": ""})

print(f"Hoàn tất! Đã tạo đủ {len(master)} items (80 item/người) và {len(backups)} dòng dự phòng trong backup_candidates.csv.")