# correction.py
# Mô-đun W2-07 (Thư): người dùng sửa nhãn (thường là Other -> nhóm COICOP phù hợp)
#
# Ràng buộc từ schema.py của Phương Anh:
#   - validate_record TỪ CHỐI khóa lạ ở cấp bản ghi => KHÔNG thêm "corrections" vào record.
#     Việc sửa nhãn được ghi vào một LOG RIÊNG (list), lưu ra file <receipt_id>.corrections.json.
#   - item.category phải là mã 2 chữ số hoặc "Other"; confidence phải là số trong 0.0..1.0.
#   - bản ghi bị từ chối (REJECTED, items rỗng) thì không có gì để sửa.
#
# Cách dùng:
#   log = []
#   apply_correction(record, 2, "09", log)      # sửa record tại chỗ, thêm 1 dòng vào log
#   category_totals(record)                      # {"01": 2760, "09": 500, ...}
#   correction_count(log)                        # số lần sửa của receipt này

import json
from datetime import datetime, timezone

try:
    from ..schema.schema import CATEGORY_OTHER, STATUS_REJECTED
except ImportError:  # chạy riêng lẻ (pytest import trực tiếp)
    CATEGORY_OTHER = "Other"
    STATUS_REJECTED = "REJECTED"

try:
    from .categorizer import COICOP_NAMES
except ImportError:
    from categorizer import COICOP_NAMES

# Confidence gán cho item do người dùng tự chọn nhóm (người dùng đã xác nhận).
# Điểm gốc của máy được giữ trong log (from_confidence), không mất.
USER_CONFIDENCE = 1.0


def valid_categories():
    # Chỉ cho chọn các nhóm nhóm đã dùng (COICOP_NAMES) hoặc "Other" (quy tắc 2 của định nghĩa nhãn)
    return list(COICOP_NAMES) + [CATEGORY_OTHER]


def apply_correction(record, item_index, new_category, log, allowed=None):
    # Đổi category của item thứ item_index. Sửa record tại chỗ và ghi một dòng vào log.
    # Trả về True nếu có thay đổi, False nếu nhãn mới trùng nhãn cũ (không tính là một lần sửa).
    allowed = allowed if allowed is not None else valid_categories()
    if record["validation"]["status"] == STATUS_REJECTED or not record["items"]:
        raise ValueError("Bản ghi bị từ chối hoặc không có item, không có gì để sửa")
    if not isinstance(item_index, int) or not 0 <= item_index < len(record["items"]):
        raise IndexError(f"item_index {item_index!r} ngoài phạm vi 0..{len(record['items']) - 1}")
    if new_category not in allowed:
        raise ValueError(f"category {new_category!r} không hợp lệ, chỉ chọn trong {allowed}")

    item = record["items"][item_index]
    old_category, old_conf = item["category"], item["confidence"]
    if new_category == old_category:
        return False

    item["category"] = new_category
    # Người dùng đã chọn nhóm => confidence = 1.0; còn chuyển về Other thì không có xác nhận nào
    item["confidence"] = USER_CONFIDENCE if new_category != CATEGORY_OTHER else 0.0
    log.append({
        "receipt_id": record["receipt_id"],
        "item_index": item_index,
        "item_name": item["name"],
        "from": old_category,
        "to": new_category,
        "from_confidence": old_conf,
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    return True


def correction_count(log):
    return len(log)


def category_totals(record):
    # Tổng tiền theo category, tiền là số nguyên đơn vị nhỏ nhất (đúng schema).
    # Chỉ cộng line_total của item; thuế/giảm giá không phân bổ vào nhóm.
    totals = {}
    for item in record["items"]:
        totals[item["category"]] = totals.get(item["category"], 0) + item["line_total"]
    return totals


def corrections_per_receipt(logs):
    # logs: {receipt_id: log}. Trả về số lần sửa trung bình trên mỗi receipt (chỉ tiêu W2-08)
    if not logs:
        return 0.0
    return sum(len(v) for v in logs.values()) / len(logs)


def save_log(log, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)


def load_log(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []
