"""Tạo bộ test MỚI (test_v2) cho phân loại COICOP, chưa từng dùng để chỉnh.

  python scripts/make_fresh_test.py            # ghi data/benchmark/test_v2_to_label.csv (cột nhãn để trống)

Quy tắc chống rò rỉ:
  - Chỉ lấy từ các hóa đơn thuộc split test (data/splits/receipt_splits.json).
  - Loại mọi hóa đơn đã có item trong items_240_master_labeled.csv hoặc backup_candidates.csv.
  - Loại tên item đã xuất hiện trong benchmark 240 item (tránh lặp lại mẫu đã thấy).
  - Script này KHÔNG chạy categorizer và KHÔNG gán nhãn. Nhãn do người khác gán độc lập, theo
    docs/Quy_tac_COICOP_va_dinh_nghia_nhan.md, trước khi xem bất kỳ dự đoán nào.
  - Lấy mẫu ngẫu nhiên cố định (seed 42), mỗi hóa đơn tối đa 3 item để không lệch về vài hóa đơn.
Tên item = tên do parser của Hà tách ra (đúng thứ pipeline đưa cho categorizer).
"""
import csv
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from src.loader.loader import load_ocr_file  # noqa: E402
from src.semantic_splitter.semantic_routing import build_lines  # noqa: E402
from src.item_parser.parser import parse_items  # noqa: E402

SEED = 42
N_TARGET = 100          # lấy dư để người gán nhãn loại bớt dòng không phải hàng hóa, còn >= 80
MAX_PER_RECEIPT = 3
OUT = HERE / "data" / "benchmark" / "test_v2_to_label.csv"
NON_GOODS = re.compile(r"\b(?:TOTAL|SUBTOTAL|CASH|CHANGE|ROUNDING|DISCOUNT|DISC|GST|TAX|VAT|SST|PAYMENT|CARD|VISA)\b", re.I)


def read_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def norm(s):
    # chỉ giữ từ toàn chữ cái (bỏ mã vạch, mã hàng, số lượng) để so tên ổn định
    return [w for w in re.sub(r"[^A-Z ]", " ", s.upper()).split() if len(w) >= 2 and w not in ("SR", "ES")]


def main():
    splits = json.loads((HERE / "data/splits/receipt_splits.json").read_text(encoding="utf-8"))
    test_ids = set(splits["test"])
    master = read_csv(HERE / "data/benchmark/items_240_master_labeled.csv")
    backup = read_csv(HERE / "data/benchmark/backup_candidates.csv")
    used_receipts = {r["receipt_id"] for r in master} | {r["receipt_id"] for r in backup}
    seen_names = {" ".join(norm(r["raw_line"])) for r in master} | {" ".join(norm(r["raw_line"])) for r in backup}

    pool = defaultdict(list)
    skipped_receipts = 0
    for rid in sorted(test_ids):
        if rid in used_receipts:
            skipped_receipts += 1
            continue
        path = HERE / "raw" / "box" / f"{rid}.txt"
        if not path.exists():
            continue
        lines = build_lines(load_ocr_file(path).boxes)
        if not lines:
            continue
        store = next((l["text"].strip() for l in lines if l.get("region") == "HEADER" and l["text"].strip()), "")
        body = [l for l in lines if l.get("region") == "BODY"]
        text_by_no = {l.get("line_no"): l["text"].strip() for l in body}
        for it in parse_items(body):
            name = (it.get("name") or "").strip()
            key = " ".join(norm(name))
            letters = sum(c.isalpha() for c in name)
            if letters < 3 or NON_GOODS.search(name) or key in seen_names:
                continue
            pool[rid].append({"receipt_id": rid, "store_hint": store, "raw_line": name, "key": key})

    rng = random.Random(SEED)
    picked, seen_keys = [], set()
    rids = sorted(pool)
    rng.shuffle(rids)
    for rid in rids:
        cand = pool[rid][:]
        rng.shuffle(cand)
        taken = 0
        for c in cand:
            if c["key"] in seen_keys:
                continue
            seen_keys.add(c["key"])
            picked.append(c)
            taken += 1
            if taken >= MAX_PER_RECEIPT:
                break
    rng.shuffle(picked)
    picked = picked[:N_TARGET]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    cols = ["item_id", "receipt_id", "split", "store_hint", "raw_line", "coicop_label", "rationale", "annotator"]
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for i, c in enumerate(picked, 1):
            w.writerow({"item_id": f"T2_{i:03d}", "receipt_id": c["receipt_id"], "split": "test",
                        "store_hint": c["store_hint"], "raw_line": c["raw_line"],
                        "coicop_label": "", "rationale": "", "annotator": ""})
    print(f"hóa đơn test: {len(test_ids)}, bỏ vì đã dùng: {skipped_receipts}, hóa đơn còn item hợp lệ: {len(pool)}")
    print(f"pool item: {sum(len(v) for v in pool.values())}; đã chọn {len(picked)} -> {OUT}")


if __name__ == "__main__":
    main()
