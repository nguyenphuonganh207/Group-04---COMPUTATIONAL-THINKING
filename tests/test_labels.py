"""W1-12: kiểm tra file nhãn assign_Nguyen_80.csv đúng yêu cầu nhóm.

Yêu cầu (Cong_viec_tuan_1): đủ 80 nhãn, mỗi nhãn có căn cứ (rationale), nhãn là mã COICOP dạng chữ
hoặc "Other". Tỷ lệ Other (mục tiêu < ~15% cho cả 240 item) chỉ được in cảnh báo, không làm fail,
vì còn chờ nhóm chốt quy tắc (xem docs/w1-08_cross_check_notes.md).
"""
import csv
import warnings
from pathlib import Path

LABELS = Path(__file__).resolve().parent.parent / "data" / "labels" / "assign_Nguyen_80.csv"
COLUMNS = ["item_id", "receipt_id", "split", "raw_line", "coicop_label", "rationale"]
VALID = {"01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12", "13", "Other"}


def _rows():
    with LABELS.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == COLUMNS
        return list(reader)


def test_has_exactly_80_unique_items():
    rows = _rows()
    assert len(rows) == 80
    assert len({r["item_id"] for r in rows}) == 80


def test_every_label_valid_and_has_rationale():
    for r in _rows():
        assert r["coicop_label"] in VALID, (r["item_id"], r["coicop_label"])
        assert r["rationale"].strip(), f"{r['item_id']} thiếu căn cứ"
        assert r["raw_line"].strip() and r["receipt_id"].strip()


def test_split_values_and_ratio():
    rows = _rows()
    assert {r["split"] for r in rows} <= {"dev", "test"}
    test_share = sum(r["split"] == "test" for r in rows) / len(rows)
    assert 0.25 <= test_share <= 0.42


def test_item_ids_belong_to_nguyen_slice():
    """Hân giao theo vòng: ITEM_001 -> Thư, ITEM_002 -> Hân, ITEM_003 -> Nguyên, ... (ID chia 3 dư 0)."""
    for r in _rows():
        assert int(r["item_id"].split("_")[1]) % 3 == 0, r["item_id"]


def test_lines_without_product_name_are_other():
    """Quy tắc chung đã thống nhất: dòng không có tên hàng (chỉ số lượng/đơn giá) -> Other."""
    import re
    junk = re.compile(r"\b(RM|SR|ZRL|PCS|BTL|BOXS|SET|X|S|T|Z|C|D|UNI)\b|RM(?=\d)", re.I)
    allowed = {"ITEM_129", "ITEM_066", "ITEM_075"}  # vẫn có mô tả hàng
    for r in _rows():
        s = re.sub(r"[\d@*()=.,\-:#]", " ", junk.sub(" ", r["raw_line"]))
        if not re.search(r"[A-Za-z]{2,}", s) and r["item_id"] not in allowed:
            assert r["coicop_label"] == "Other", (r["item_id"], r["raw_line"])


def test_other_ratio_reported():
    rows = _rows()
    ratio = sum(r["coicop_label"] == "Other" for r in rows) / len(rows)
    if ratio >= 0.15:
        warnings.warn(f"Other = {ratio:.1%} (mục tiêu < 15% cho toàn bộ 240 item) - chờ nhóm chốt")


def test_no_coicop_1999_codes():
    """COICOP 2018: ma 12 la bao hiem/tai chinh; cham soc ca nhan dung 13."""
    for r in _rows():
        assert r["coicop_label"] != "12", (r["item_id"], "dung 13 cho cham soc ca nhan")
