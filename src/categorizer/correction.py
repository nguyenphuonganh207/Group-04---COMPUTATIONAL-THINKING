# correction.py
# Mô-đun W2-07 (Thư): người dùng sửa nhãn (thường là Other -> nhóm COICOP phù hợp)
#
# Ràng buộc từ schema.py của Phương Anh:
#   - validate_record TỪ CHỐI khóa lạ ở cấp bản ghi => KHÔNG thêm "corrections" vào record.
#     Việc sửa nhãn được ghi vào một LOG RIÊNG (list), lưu ra file <receipt_id>.corrections.json.
#   - item.category phải là mã 2 chữ số hoặc "Other"; confidence phải là số trong 0.0..1.0.
#   - bản ghi bị từ chối (REJECTED, items rỗng) thì không có gì để sửa.
#
# Cách dùng trong code:
#   log = []
#   apply_correction(record, 2, "09", log)      # sửa record tại chỗ, thêm 1 dòng vào log
#   category_totals(record)                      # {"01": 2760, "09": 500, ...}
#   correction_count(log)                        # số lần sửa của receipt này
#
# Cách chạy trực tiếp từ dòng lệnh (CLI):
#   python -m src.categorizer.correction ket_qua.json -s 2=09
#   python -m src.categorizer.correction ket_qua.json          # chế độ hỏi-đáp từng dòng Other

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

try:
    from ..schema.schema import CATEGORY_OTHER, STATUS_REJECTED
except ImportError:  # chạy riêng lẻ (pytest import trực tiếp)
    CATEGORY_OTHER = "Other"
    STATUS_REJECTED = "REJECTED"

try:
    from .categorizer import COICOP_NAMES, learn_correction
except ImportError:
    from categorizer import COICOP_NAMES, learn_correction

# Confidence gán cho item do người dùng tự chọn nhóm (người dùng đã xác nhận).
# Điểm gốc của máy được giữ trong log (from_confidence), không mất.
USER_CONFIDENCE = 1.0


def valid_categories():
    # Chỉ cho chọn các nhóm nhóm đã dùng (COICOP_NAMES) hoặc "Other" (quy tắc 2 của định nghĩa nhãn)
    return list(COICOP_NAMES) + [CATEGORY_OTHER]


def list_other_items(record):
    # Trả về danh sách [(item_index, item), ...] của các dòng đang có category == "Other"
    if record.get("validation", {}).get("status") == STATUS_REJECTED:
        return []
    return [
        (idx, item)
        for idx, item in enumerate(record.get("items") or [])
        if item.get("category") == CATEGORY_OTHER
    ]


def apply_correction(record, item_index, new_category, log, allowed=None, learn=False):
    # Đổi category của item thứ item_index. Sửa record tại chỗ và ghi một dòng vào log.
    # Nếu learn=True, ghi nhớ luôn mặt hàng này vào LEARNED_RULES để tự phân loại ở các hóa đơn sau.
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
    if learn and new_category != CATEGORY_OTHER:
        learn_correction(item["name"], new_category)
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


def learn_from_log(log):
    """Nạp toàn bộ các mục đã sửa trong log vào bộ nhớ tự học LEARNED_RULES."""
    learned = 0
    for entry in log or []:
        if learn_correction(entry.get("item_name", ""), entry.get("to", "")):
            learned += 1
    return learned


def _normalize_code(choice):
    """Chuẩn hóa mã người dùng nhập ở chế độ tương tác (VD: '1' -> '01', '0=01' -> '01', 'other' -> 'Other')."""
    s = choice.strip()
    if "=" in s:
        _, _, s = s.partition("=")
        s = s.strip()
    if s.isdigit() and len(s) == 1:
        s = f"0{s}"
    elif s.lower() == "other":
        s = CATEGORY_OTHER
    return s


def interactive_correct(record, log=None, input_fn=input, output_fn=print):
    # Hỏi người dùng sửa nhãn từng item đang là "Other" trong record
    if log is None:
        log = []
    others = list_other_items(record)
    if not others:
        output_fn("Không có item nào thuộc nhóm Other cần sửa.")
        return log

    output_fn("Danh sách mã COICOP hợp lệ:")
    for code, desc in COICOP_NAMES.items():
        output_fn(f"  {code}: {desc}")
    output_fn(f"\nTìm thấy {len(others)} item đang ở nhóm Other:")
    for idx, item in others:
        prompt = f"  [{idx}] {item['name']} (line_total={item['line_total']}) -> Nhập mã mới (Enter để giữ Other): "
        while True:
            try:
                raw_choice = input_fn(prompt)
            except (EOFError, KeyboardInterrupt):
                output_fn("\nĐã dừng nhập sửa nhãn.")
                return log
            choice = _normalize_code(raw_choice)
            if not choice:
                break
            try:
                apply_correction(record, idx, choice, log)
                break
            except ValueError as exc:
                output_fn(f"  [!] {exc}. Vui lòng nhập lại (ví dụ: 01, 02, 05, 06, 07, 09, 11, 13 hoặc Enter để bỏ qua).")
    return log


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


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="python -m src.categorizer.correction",
        description="Xem và sửa nhãn Other cho bản ghi receipt JSON.",
    )
    ap.add_argument("receipt_json", help="Đường dẫn file .json của hóa đơn")
    ap.add_argument(
        "-s", "--set",
        action="append",
        default=[],
        metavar="INDEX=CATEGORY",
        help="Sửa trực tiếp item thứ INDEX sang mã CATEGORY (ví dụ: -s 2=09 -s 4=02)",
    )
    ap.add_argument(
        "--log",
        help="Đường dẫn file lưu log sửa nhãn (mặc định: <receipt_json>.corrections.json)",
    )
    args = ap.parse_args(argv)

    path = Path(args.receipt_json)
    if not path.exists():
        print(f"[!] Không tìm thấy file {path!r}. Hãy tạo file trước (ví dụ: python -m src raw/box/X51005442361.txt -o {path})")
        return 1
    record = json.loads(path.read_text(encoding="utf-8"))
    log_path = Path(args.log) if args.log else path.with_suffix(".corrections.json")
    log = load_log(log_path)

    if record.get("validation", {}).get("status") == STATUS_REJECTED or not record.get("items"):
        print(f"[!] Hóa đơn {path.name} có trạng thái REJECTED (không có item nào), không thể sửa nhãn.")
        return 1

    if args.set:
        for pair in args.set:
            idx_str, sep, cat_code = pair.partition("=")
            if not sep or not idx_str.strip().isdigit():
                print(f"[!] Định dạng sai: {pair!r} (cần INDEX=CATEGORY, ví dụ -s 0=01)")
                return 1
            try:
                apply_correction(record, int(idx_str.strip()), _normalize_code(cat_code), log)
            except (IndexError, ValueError) as exc:
                print(f"[!] Không thể sửa {pair!r}: {exc}")
                return 1
    else:
        interactive_correct(record, log)

    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    save_log(log, log_path)
    print(f"Đã lưu bản ghi ({correction_count(log)} lần sửa) vào {path} và log tại {log_path}")
    print("Tổng tiền theo nhóm sau khi sửa:", category_totals(record))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
