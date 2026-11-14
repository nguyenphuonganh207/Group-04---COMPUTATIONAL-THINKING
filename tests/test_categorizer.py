# test_categorizer.py
# Chạy từ thư mục gốc repo: pytest tests/test_categorizer.py
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "categorizer"))

from categorizer import (categorize_item, categorize_receipt,  # noqa: E402
                         normalize_name, other_ratio)


def test_tieu_chi_hoan_thanh():
    # "MILK" cho ra mã 01
    assert categorize_item("MILK")[0] == "01"
    # item lạ cho ra Other
    assert categorize_item("MYSTERY ITEM XYZ")[0] == "Other"


def test_chuan_hoa_ten():
    # mã vạch, đơn vị đo, số lượng bị bỏ
    assert normalize_name("9556939040116 KF MODELLING CLAY KIDDY FISH") == "KF MODELLING CLAY KIDDY FISH"
    assert normalize_name("Mineral Water 500ml") == "MINERAL WATER"
    assert normalize_name("PANADOL ACTIFAST 10S") == "PANADOL ACTIFAST"


def test_ban_ghi_mau_cua_phuong_anh():
    # dùng item trong bản ghi mẫu của schema
    assert categorize_item("PANADOL ACTIFAST 10S")[0] == "06"
    assert categorize_item("MINERAL WATER 500ML")[0] == "01"
    assert categorize_item("MYSTERY ITEM XYZ")[0] == "Other"


def test_receipt_1_cua_khoi():
    # item trong receipt_1.txt: có chữ FISH (nhóm 01) nhưng thật ra là đồ chơi
    category, conf = categorize_item("9556939040116 KF MODELLING CLAY KIDDY FISH")
    assert category == "09"
    assert conf < 0.9  # bị trừ điểm vì hai nhóm gần nhau


def test_receipt_bi_tu_choi():
    # guardrail từ chối thì không gán category, items vẫn rỗng
    record = {
        "guardrail": {"is_receipt": False, "score": 3, "reasons": ["no items"]},
        "items": [],
        "validation": {"status": "REJECTED", "warnings": []},
    }
    categorize_receipt(record)
    assert record["items"] == []


def test_receipt_binh_thuong():
    record = {
        "guardrail": {"is_receipt": True, "score": 7, "reasons": []},
        "items": [
            {"name": "MILK 1L", "quantity": 1, "unit_price": 650, "line_total": 650},
            {"name": "ZZZ QQQ", "quantity": 1, "unit_price": 100, "line_total": 100},
        ],
        "validation": {"status": "OK", "warnings": []},
    }
    categorize_receipt(record)
    assert record["items"][0]["category"] == "01"
    assert record["items"][1]["category"] == "Other"
    assert other_ratio(record["items"]) == 0.5
    # Other thì needs_review = True, còn lại False
    assert record["items"][0]["needs_review"] is False
    assert record["items"][1]["needs_review"] is True

