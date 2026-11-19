# test_correction.py - luồng category -> người dùng sửa nhãn -> record/report cập nhật
# Chạy: pytest tests/test_correction.py
# Test dùng validate_record THẬT của Phương Anh (trong repo: src.schema.schema; ở đây: bản copy tests/_ref).
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "src" / "categorizer"))
sys.path.insert(0, str(HERE.parents[0]))   # gốc repo, để import src.schema.schema
try:
    from src.schema.schema import sample_record, validate_record, empty_record  # chạy trong repo
except ImportError:
    sys.path.insert(0, str(HERE / "_ref"))
    from schema import sample_record, validate_record, empty_record  # noqa: E402

from categorizer import categorize_receipt, needs_review  # noqa: E402
from correction import (apply_correction, category_totals, correction_count,  # noqa: E402
                        corrections_per_receipt, interactive_correct,
                        list_other_items, load_log, main as correction_main,
                        save_log)


def fresh():
    # bản ghi mẫu, xóa category để máy gán lại
    r = sample_record()
    for it in r["items"]:
        it["category"], it["confidence"] = "Other", 0.0
    return categorize_receipt(r)


def test_known_va_unknown():
    r = fresh()
    assert [i["category"] for i in r["items"]] == ["06", "01", "Other"]
    assert [needs_review(i) for i in r["items"]] == [False, False, True]
    assert validate_record(r) == []


def test_sua_nhan_other_thanh_nhom_dung():
    r, log = fresh(), []
    assert category_totals(r) == {"06": 2500, "01": 260, "Other": 500}
    assert apply_correction(r, 2, "09", log) is True
    assert r["items"][2]["category"] == "09"
    assert r["items"][2]["confidence"] == 1.0
    assert category_totals(r) == {"06": 2500, "01": 260, "09": 500}   # report nhận nhóm mới
    assert sum(category_totals(r).values()) == 3260                  # tổng tiền không đổi
    assert correction_count(log) == 1
    assert log[0]["from"] == "Other" and log[0]["to"] == "09" and log[0]["from_confidence"] == 0.0
    assert validate_record(r) == []        # bản ghi vẫn hợp lệ theo schema của Phương Anh
    assert set(r.keys()) == set(sample_record().keys())    # không thêm khóa lạ vào record


def test_sua_trung_nhan_cu_khong_tinh():
    r, log = fresh(), []
    assert apply_correction(r, 0, "06", log) is False
    assert log == []


def test_nhan_khong_hop_le_hoac_index_sai():
    r, log = fresh(), []
    with pytest.raises(ValueError):
        apply_correction(r, 2, "99", log)       # mã không thuộc nhóm đã dùng
    with pytest.raises(ValueError):
        apply_correction(r, 2, "bia", log)
    with pytest.raises(IndexError):
        apply_correction(r, 7, "09", log)
    assert log == [] and r["items"][2]["category"] == "Other"   # lỗi thì không đổi gì


def test_ban_ghi_bi_tu_choi_khong_sua_duoc():
    r = empty_record("X1")
    with pytest.raises(ValueError):
        apply_correction(r, 0, "01", [])


def test_sua_lai_nhieu_lan_va_log_day_du():
    r, log = fresh(), []
    apply_correction(r, 2, "09", log)
    apply_correction(r, 2, "05", log)
    assert correction_count(log) == 2
    assert [(e["from"], e["to"]) for e in log] == [("Other", "09"), ("09", "05")]


def test_luu_va_doc_log(tmp_path):
    r, log = fresh(), []
    apply_correction(r, 2, "09", log)
    p = tmp_path / "X1.corrections.json"
    save_log(log, p)
    assert load_log(p) == log
    assert load_log(tmp_path / "khong_co.json") == []


def test_corrections_per_receipt():
    assert corrections_per_receipt({"A": [1, 2], "B": []}) == 1.0
    assert corrections_per_receipt({}) == 0.0


def test_list_other_items_va_interactive_correct():
    r = fresh()
    others = list_other_items(r)
    assert len(others) == 1 and others[0][0] == 2
    inputs = iter(["06"])
    log = interactive_correct(r, input_fn=lambda _: next(inputs), output_fn=lambda *_: None)
    assert len(log) == 1
    assert r["items"][2]["category"] == "06"
    assert list_other_items(r) == []


def test_correction_cli_set(tmp_path):
    import json
    r = fresh()
    p = tmp_path / "sample.json"
    p.write_text(json.dumps(r), encoding="utf-8")
    assert correction_main([str(p), "-s", "2=06"]) == 0
    updated = json.loads(p.read_text(encoding="utf-8"))
    assert updated["items"][2]["category"] == "06"
    log = load_log(tmp_path / "sample.corrections.json")
    assert len(log) == 1 and log[0]["to"] == "06"


def test_v5_tu_hoc_tu_lan_sua_cua_nguoi_dung():
    from categorizer import categorize_item, clear_learned_rules
    from correction import learn_from_log
    clear_learned_rules()
    try:
        # Hóa đơn 1: "ASAHI 330ML" chưa có trong từ điển -> Other
        assert categorize_item("ASAHI 330ML")[0] == "Other"
        r1 = fresh()
        r1["items"][2]["name"] = "ASAHI 330ML"
        log = []
        apply_correction(r1, 2, "02", log, learn=True)

        # Hóa đơn 2: gặp lại "ASAHI 500ML" (cùng tên chuẩn hóa "ASAHI") -> tự nhận ra nhóm 02 (conf=0.85)
        assert categorize_item("ASAHI 500ML") == ("02", 0.85)

        # Thử nạp lại từ log
        clear_learned_rules()
        assert categorize_item("ASAHI 330ML")[0] == "Other"
        assert learn_from_log(log) == 1
        assert categorize_item("ASAHI 330ML") == ("02", 0.85)
    finally:
        clear_learned_rules()

