"""Demo phần của Thư: categorizer + correction (chạy riêng, không cần các module khác).

Chạy từ thư mục gốc của repo:
    python demo_thu.py            (đặt file này ở thư mục gốc repo)
"""
import os
import sys
from pathlib import Path

# Demo không được ghi đè/xóa bộ nhớ tự học thật (results/categorizer/learned_rules.json)
os.environ.setdefault("SMART_RECEIPT_LEARNED_RULES", "")
sys.path.insert(0, str(Path(__file__).resolve().parent / "src" / "categorizer"))
import categorizer as cat
import correction as cor

# (tên item như parser của Hà đưa ra, thành tiền theo đơn vị nhỏ nhất)
ITEMS = [
    ("MILK 1L", 650),
    ("O.C. WHITE 2.13", 1065),
    ("NASI LEMAK (B)", 700),
    ("PANADOL 500MG 10S", 890),
    ("MYSTERY ITEM XYZ", 1200),       # item lạ -> Other
    ("ASAHI 330ML", 900),             # biết là bia nhưng từ điển chưa có -> Other
]

record = {
    "receipt_id": "DEMO_001",
    "validation": {"status": "OK"},
    "guardrail": {"is_receipt": True},
    "items": [{"name": n, "quantity": 1, "unit_price": p, "line_total": p} for n, p in ITEMS],
}

print("=== 1. Phân loại tự động ===")
cat.categorize_receipt(record)
for i, it in enumerate(record["items"]):
    flag = "  <-- cần xem lại (Other)" if cat.needs_review(it) else ""
    print(f"[{i}] {it['name']:<22} -> {it['category']:<6} conf={it['confidence']}{flag}")
print(f"Tỷ lệ Other: {cat.other_ratio(record['items']):.0%}")

print("\n=== 2. Tổng tiền theo nhóm TRƯỚC khi sửa ===")
before = cor.category_totals(record)
print(before)

print("\n=== 3. Người dùng sửa nhãn ===")
log = []
cor.apply_correction(record, 4, "09", log)   # MYSTERY ITEM XYZ -> 09
cor.apply_correction(record, 5, "02", log)   # ASAHI -> 02 (bia)
for row in log:
    print(f"  {row['item_name']}: {row['from']} -> {row['to']} (conf cũ {row['from_confidence']})")
print("Số lần sửa của receipt:", cor.correction_count(log))

print("\n=== 4. Tổng tiền theo nhóm SAU khi sửa ===")
after = cor.category_totals(record)
print(after)
print("Tổng không đổi:", sum(before.values()) == sum(after.values()), f"({sum(after.values())})")

print("\n=== 5. [Cải tiến 1] Ngữ cảnh Tên cửa hàng (Store-Context: Siêu thị 01 vs Nhà hàng 11) ===")
dish = "1 STEAMED GINGER CHICKEN"
print(f"  {dish!r} tại 'AEON SUPERMARKET'                  -> {cat.categorize(dish, store='AEON SUPERMARKET')}")
print(f"  {dish!r} tại 'ONE ONE THREE SEAFOOD RESTAURANT' -> {cat.categorize(dish, store='ONE ONE THREE SEAFOOD RESTAURANT')}")

print("\n=== 6. [Cải tiến 2] Tự học từ lần sửa của người dùng (Human-in-the-loop Memory) ===")
cor.learn_from_log(log)
print("  Sang hóa đơn mới, gặp lại 'ASAHI 500ML' ->", cat.categorize("ASAHI 500ML"), "(không cần sửa tay lần 2!)")
cat.clear_learned_rules()

print("\n=== 7. [Cải tiến 3] So khớp xấp xỉ chống lỗi OCR (Fuzzy OCR Matching, lệch 1 ký tự) ===")
for typo in ("PARACETAM0L 500MG", "CHOCLATE BAR", "BISCIUT 200G"):
    print(f"  {typo:<22} -> {cat.categorize(typo)}")

print("\n=== 8. [Cải tiến 4] Phá thế hòa theo nhóm đa số trên hóa đơn (Receipt-level Majority Voting) ===")
print("  Đứng lẻ: 'BOOKHOLDER BAGSET' (hòa giữa 09 Sách & 05 Túi) ->", cat.categorize("BOOKHOLDER BAGSET"))
stationery_receipt = {
    "receipt_id": "DEMO_002",
    "validation": {"status": "OK"},
    "guardrail": {"is_receipt": True},
    "items": [
        {"name": "NOTEBOOK A4", "quantity": 1, "unit_price": 400, "line_total": 400},
        {"name": "PILOT GELPEN", "quantity": 1, "unit_price": 350, "line_total": 350},
        {"name": "BOOKHOLDER BAGSET", "quantity": 1, "unit_price": 1200, "line_total": 1200},
    ],
}
cat.categorize_receipt(stationery_receipt)
print("  Trong hóa đơn văn phòng phẩm (đa số nhóm 09)       ->",
      (stationery_receipt["items"][2]["category"], stationery_receipt["items"][2]["confidence"]))


