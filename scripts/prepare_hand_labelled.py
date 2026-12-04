"""Chuyển nhãn tay của Hà (hand_labelled_*.csv, mức dòng) sang định dạng benchmark mức món cho compare_models.py.

  python scripts/prepare_hand_labelled.py

Đọc : data/benchmark/hand_labelled/hand_labelled_dev.csv, hand_labelled_test_200.csv (lấy từ nhánh origin/data)
Ghi : data/benchmark/hand_labelled/dev_items.csv, test_200_items.csv

Mỗi dòng ra là một món có nhãn COICOP. Các quy ước (ghi rõ để người đọc kết quả biết giới hạn):
  - raw_line = cột `name` do người gán nhãn làm sạch (tách việc phân loại khỏi việc tách món của parser);
    thiếu tên thì dùng nguyên dòng `text`.
  - store_hint = dòng giống tên cửa hàng nhất trong 8 dòng đầu (xấp xỉ, bỏ dòng địa chỉ/số). Có thể rỗng.
  - source = SROIE (Malaysia) hoặc WildReceipt (Mỹ, ảnh chụp), theo cột batch.
  - exposed = 1 nếu hóa đơn đã nằm trong benchmark test v1 (từ điển đã được chỉnh khi nhìn các dòng đó).
Script chỉ đọc nhãn, không chạy bộ phân loại.
"""
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
HL = HERE / "data" / "benchmark" / "hand_labelled"
MASTER = HERE / "data" / "benchmark" / "items_240_master_labeled.csv"
NOISE = re.compile(r"TAX\s+INVOICE|INVOICE|RECEIPT|CASH\s*BILL|WELCOME|COPY|THANK|GST\s*(?:REG|ID|NO)", re.I)
ADDRESS = re.compile(r"\b(?:JALAN|JLN|TAMAN|ROAD|RD|STREET|ST|AVE|AVENUE|BLVD|SUITE|FLR|FLOOR|LEVEL|TEL|PHONE|FAX)\b", re.I)
COLUMNS = ["item_id", "receipt_id", "split", "store_hint", "raw_line", "coicop_label", "rationale",
           "annotator", "source", "exposed", "line_no", "batch"]


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def guess_store(lines):
    for text in lines[:8]:
        t = text.strip()
        letters = sum(c.isalpha() for c in t)
        if (letters >= 4 and t[:1].isalpha() and letters / len(t) >= 0.7
                and not NOISE.search(t) and not ADDRESS.search(t)):
            return t
    return ""


def convert(src, split, prefix, exposed_receipts):
    rows = read(src)
    by = {}
    for r in rows:
        by.setdefault(r["receipt_id"], []).append(r)
    out, n = [], 0
    for rid, lines in by.items():
        lines.sort(key=lambda x: int(x["line_no"]))
        store = guess_store([x["text"] for x in lines])
        for r in lines:
            if not r["coicop"]:
                continue
            n += 1
            out.append({
                "item_id": f"{prefix}_{n:04d}", "receipt_id": rid, "split": split, "store_hint": store,
                "raw_line": (r["name"] or r["text"]).strip(), "coicop_label": r["coicop"].strip(),
                "rationale": r["note"], "annotator": "hand_labelled",
                "source": "WildReceipt" if r["batch"] == "wildreceipt_120" else "SROIE",
                "exposed": "1" if rid in exposed_receipts else "0", "line_no": r["line_no"], "batch": r["batch"],
            })
    return out


def write(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)


def main():
    dev_src, test_src = HL / "hand_labelled_dev.csv", HL / "hand_labelled_test_200.csv"
    for p in (dev_src, test_src):
        if not p.exists():
            sys.exit(f"Thiếu {p}. Lấy từ nhánh origin/data: git show origin/data:{p.name}")
    exposed = set()
    if MASTER.exists():
        exposed = {r["receipt_id"] for r in read(MASTER) if r["split"] == "test"}
    dev = convert(dev_src, "dev", "HLD", set())
    test = convert(test_src, "test", "HLT", exposed)
    write(HL / "dev_items.csv", dev)
    write(HL / "test_200_items.csv", test)
    print(f"dev : {len(dev)} món -> {HL / 'dev_items.csv'}")
    print(f"test: {len(test)} món ({sum(r['exposed'] == '1' for r in test)} món thuộc hóa đơn đã phơi nhiễm; "
          f"{sum(r['source'] == 'WildReceipt' for r in test)} món WildReceipt) -> {HL / 'test_200_items.csv'}")
    print(f"store_hint rỗng: dev {sum(not r['store_hint'] for r in dev)}/{len(dev)}, test {sum(not r['store_hint'] for r in test)}/{len(test)}")


if __name__ == "__main__":
    main()
