# test_categorizer.py
# Chạy từ thư mục gốc repo: pytest tests/test_categorizer.py
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "categorizer"))

from categorizer import (categorize_item, categorize_receipt,  # noqa: E402
                         normalize_name, other_ratio, needs_review)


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
    # [v2] không lưu trường needs_review nữa, suy ra từ category
    assert "needs_review" not in record["items"][0]
    assert needs_review(record["items"][0]) is False
    assert needs_review(record["items"][1]) is True



# ---- [v2] test cho điểm 1 và 2 ----
def test_v2_tu_khoa_tong_quat():
    assert categorize_item("CARLSBERG CAN 320ML")[0] == "02"
    assert categorize_item("COKE 1.5L")[0] == "01"
    assert categorize_item("V-POWER 97")[0] == "07"
    assert categorize_item("CAPPUCINO")[0] == "11"


def test_v2_ky_hieu_mang_ve_la_11():
    assert categorize_item("TEH (B) 2 X 2.20")[0] == "11"
    assert categorize_item("TOAST (B) - CHEESE")[0] == "11"      # CHEESE vốn là 01
    assert categorize_item("AYAMGORENG(TA)")[0] == "11"
    assert categorize_item("NASI T.AWAY")[0] == "11"


def test_v2_bia_van_la_02_du_co_ky_hieu():
    assert categorize_item("TIGER BEER (B)")[0] == "02"          # quy tắc 8


def test_v2_khong_co_ky_hieu_thi_khong_doi():
    assert categorize_item("CHEESE 200G")[0] == "01"
    assert categorize_item("MYSTERY ITEM XYZ")[0] == "Other"


def test_v2_ham_categorize_theo_hop_dong_pipeline():
    # pipeline.py gọi categorizer.categorize(name) và mong nhận (category, confidence)
    import categorizer
    category, conf = categorizer.categorize("MILK 1L")
    assert category == "01" and isinstance(conf, float)
    assert categorizer.categorize("MYSTERY ITEM XYZ") == ("Other", 0.0)


def test_v5_store_context_nha_hang_va_sieu_thi():
    # Cùng một món "STEAMED GINGER CHICKEN" hoặc "WHITE RICE":
    # - Mua ở siêu thị (hoặc không rõ store) -> 01 (Thực phẩm)
    # - Ăn tại nhà hàng / quán cafe -> 11 (Nhà hàng), nhưng bia ở nhà hàng vẫn là 02 (quy tắc 8)
    assert categorize_item("1 STEAMED GINGER CHICKEN", store="AEON SUPERMARKET")[0] == "01"
    assert categorize_item("1 STEAMED GINGER CHICKEN", store="ONE ONE THREE SEAFOOD RESTAURANT")[0] == "11"
    assert categorize_item("WHITE RICE", store="RESTORAN WAN SHENG")[0] == "11"
    assert categorize_item("CARLSBERG CAN 320ML", store="ONE ONE THREE SEAFOOD RESTAURANT")[0] == "02"


def test_v6_fuzzy_ocr_matching_tu_dai():
    # Từ dài >= 6 ký tự bị lỗi OCR 1 chữ cái (nhầm O->0, thiếu chữ, đảo 2 chữ liền kề)
    assert categorize_item("PARACETAM0L 500MG") == ("06", 0.7)
    assert categorize_item("CHOCLATE BAR") == ("01", 0.7)
    assert categorize_item("BISCIUT 200G") == ("01", 0.7)


def test_v6_receipt_majority_voting_pha_the_hoa():
    # Dòng "BOOK BAG" vừa trúng BOOK (09: 0.75) vừa trúng BAG (05: 0.75) -> bị trừ 0.2 còn 0.55 < 0.6 (Other)
    assert categorize_item("BOOKHOLDER BAGSET") == ("Other", 0.55)
    # Nhưng nếu nằm trong hóa đơn nhà sách có đa số mặt hàng là 09, hệ thống phá thế hòa về 09
    record = {
        "guardrail": {"is_receipt": True},
        "validation": {"status": "OK"},
        "items": [
            {"name": "NOTEBOOK A4"},
            {"name": "PILOT GELPEN"},
            {"name": "BOOKHOLDER BAGSET"},
        ],
    }
    categorize_receipt(record)
    assert [it["category"] for it in record["items"]] == ["09", "09", "09"]
    assert record["items"][2]["confidence"] == 0.7


