import copy
import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import receipts
from src.categorizer import clear_learned_rules, normalize_name

client = TestClient(app)


@pytest.fixture
def isolated_env(monkeypatch, tmp_path):
    """Cô lập bộ nhớ learned_rules.json và trạng thái workspace trong từng test."""
    learned_file = tmp_path / "learned_rules.json"
    monkeypatch.setenv("SMART_RECEIPT_LEARNED_RULES", str(learned_file))
    clear_learned_rules(persist=False)

    prev_records = copy.deepcopy(receipts._RECORDS)
    prev_lines = copy.deepcopy(receipts._LINES)
    prev_logs = copy.deepcopy(receipts._LOGS)
    prev_init = copy.deepcopy(receipts._INITIAL_TOTALS)
    prev_ws = list(receipts._WORKSPACE_IDS)
    prev_manual = copy.deepcopy(receipts._MANUAL._data)

    yield learned_file

    clear_learned_rules(persist=False)
    receipts._RECORDS.clear()
    receipts._RECORDS.update(prev_records)
    receipts._LINES.clear()
    receipts._LINES.update(prev_lines)
    receipts._LOGS.clear()
    receipts._LOGS.update(prev_logs)
    receipts._INITIAL_TOTALS.clear()
    receipts._INITIAL_TOTALS.update(prev_init)
    receipts._WORKSPACE_IDS[:] = prev_ws
    receipts._MANUAL._data.clear()
    receipts._MANUAL._data.update(prev_manual)


def test_draft_review_edit_missing_fields_then_save(isolated_env, monkeypatch):
    monkeypatch.setattr(receipts, "_ensure_seeded", lambda: None)
    rid = "DRAFT_MISSING_TEST"
    draft_record = {
        "receipt_id": rid,
        "guardrail": {"is_receipt": True, "score": 7, "reasons": []},
        "store": None,
        "date": None,
        "date_ambiguous": False,
        "items": [
            {
                "name": "FRESH MILK",
                "quantity": 1,
                "unit_price": 650,
                "line_total": 650,
                "category": "01",
                "confidence": 0.9,
            },
            {
                "name": "MYSTERY GADGET X99",
                "quantity": 1,
                "unit_price": 1350,
                "line_total": 1350,
                "category": receipts.CATEGORY_OTHER,
                "confidence": 0.0,
            },
        ],
        "totals": {
            "subtotal": None,
            "tax": 0,
            "discount": 0,
            "rounding": 0,
            "extracted_total": None,
            "total_candidates": [],
            "calculated_total": 2000,
        },
        "validation": {"status": "NEEDS_REVIEW", "warnings": ["Missing date"]},
    }
    receipts._RECORDS[rid] = copy.deepcopy(draft_record)
    receipts._LINES[rid] = []
    receipts._LOGS[rid] = []
    receipts._INITIAL_TOTALS[rid] = receipts.category_totals(draft_record)
    receipts._MANUAL.clear(rid)
    if rid in receipts._WORKSPACE_IDS:
        receipts._WORKSPACE_IDS.remove(rid)

    # 1. Chưa save -> saved == False và có thể xem chi tiết qua GET /{receipt_id}
    detail = client.get(f"/api/receipts/{rid}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["saved"] is False
    assert body["record"]["items"][0]["can_edit_category"] is False
    assert body["record"]["items"][1]["can_edit_category"] is True

    # 2. Nhập ngày sai định dạng bị chặn 400
    bad_date = client.patch(f"/api/receipts/{rid}", json={"date": "04/12/2026"})
    assert bad_date.status_code == 400

    # 3. Sửa thông tin thiếu (store, date, total) + gán Other -> 05 + Save vào Workspace
    saved_res = client.post(
        "/api/receipts/save",
        json={
            "receipt_id": rid,
            "store": "CORNER GROCER",
            "date": "2026-12-04",
            "extracted_total_cents": 2000,
            "manual_labels": {"1": "05"},
        },
    )
    assert saved_res.status_code == 200
    saved_state = saved_res.json()["saved_receipt"]
    assert saved_state["saved"] is True
    assert saved_state["record"]["store"] == "CORNER GROCER"
    assert saved_state["record"]["date"] == "2026-12-04"
    assert saved_state["record"]["totals"]["extracted_total"] == 2000
    assert saved_state["record"]["validation"]["status"] == "OK"
    assert saved_state["record"]["items"][1]["display_label"] == "05"

    # 4. Đã ghi xuống learned_rules.json
    assert isolated_env.exists()
    persisted = json.loads(isolated_env.read_text(encoding="utf-8"))
    assert persisted["rules"][normalize_name("MYSTERY GADGET X99")] == "05"


def test_only_other_category_can_be_labeled_and_persisted_to_learned_rules(isolated_env, monkeypatch):
    monkeypatch.setattr(receipts, "_ensure_seeded", lambda: None)
    rid = "OTHER_ONLY_LEARN_TEST"
    receipts._RECORDS[rid] = {
        "receipt_id": rid,
        "guardrail": {"is_receipt": True, "score": 8, "reasons": []},
        "store": "TEST STORE",
        "date": "2026-12-04",
        "items": [
            {
                "name": "QUARKZ WIDGET 42",
                "quantity": 1,
                "unit_price": 1200,
                "line_total": 1200,
                "category": receipts.CATEGORY_OTHER,
                "confidence": 0.0,
            },
            {
                "name": "BOTTLED WATER",
                "quantity": 1,
                "unit_price": 300,
                "line_total": 300,
                "category": "01",
                "confidence": 0.9,
            },
        ],
        "totals": {"extracted_total": 1500, "calculated_total": 1500, "tax": 0, "discount": 0, "rounding": 0},
        "validation": {"status": "OK", "warnings": []},
    }
    receipts._INITIAL_TOTALS[rid] = receipts.category_totals(receipts._RECORDS[rid])

    # Không được sửa nhãn món không phải Other ở cả /manual-label và /correct
    r_ml = client.post(
        "/api/receipts/manual-label",
        json={"receipt_id": rid, "item_index": 1, "manual_label": "11"},
    )
    assert r_ml.status_code == 400
    r_corr = client.post(
        "/api/receipts/correct",
        json={"receipt_id": rid, "item_index": 1, "new_category": "11"},
    )
    assert r_corr.status_code == 400
    assert not isolated_env.exists()

    # Sửa món Other -> ghi vào learned_rules.json
    ok = client.post(
        "/api/receipts/manual-label",
        json={"receipt_id": rid, "item_index": 0, "manual_label": "05"},
    )
    assert ok.status_code == 200
    assert isolated_env.exists()
    data = json.loads(isolated_env.read_text(encoding="utf-8"))
    norm = normalize_name("QUARKZ WIDGET 42")
    assert data["rules"][norm] == "05"

    # Khôi phục về Other (null) -> gỡ khỏi learned_rules.json
    undo = client.post(
        "/api/receipts/manual-label",
        json={"receipt_id": rid, "item_index": 0, "manual_label": None},
    )
    assert undo.status_code == 200
    data_after = json.loads(isolated_env.read_text(encoding="utf-8"))
    assert norm not in data_after["rules"]


def test_cross_receipt_learning_real_mr_diy_pair(isolated_env):
    # Hóa đơn #1: X51005757346 (MR. D.I.Y. 23/03/2018) phân tích ở chế độ nháp (auto_save=False)
    r1 = client.post(
        "/api/receipts/analyze",
        json={"sample_id": "X51005757346", "auto_save": False},
    )
    assert r1.status_code == 200
    s1 = r1.json()
    assert s1["saved"] is False
    items1 = s1["record"]["items"]
    other_idx = next(
        it["index"]
        for it in items1
        if "DOUBLE EXT BOX" in it["name"].upper() and it["predicted_label"] == receipts.CATEGORY_OTHER
    )

    # Người dùng gán Other -> 05 -> tự lưu xuống learned_rules.json
    labeled = client.post(
        "/api/receipts/manual-label",
        json={"receipt_id": "X51005757346", "item_index": other_idx, "manual_label": "05"},
    )
    assert labeled.status_code == 200
    assert isolated_env.exists()

    # Hóa đơn #2 MỚI (X51007103641 - MR. D.I.Y. 19/04/2018): tự động nhận diện 05 (learned 0.85)
    r2 = client.post(
        "/api/receipts/analyze",
        json={"sample_id": "X51007103641", "auto_save": False},
    )
    assert r2.status_code == 200
    items2 = r2.json()["record"]["items"]
    matched = next(it for it in items2 if "DOUBLE EXT BOX" in it["name"].upper())
    assert matched["predicted_label"] == "05"
    assert matched["confidence"] == pytest.approx(0.85)
    assert matched["method"] == "learned"
    assert matched["can_edit_category"] is False


def test_rejected_receipt_cannot_be_saved_and_manual_save_works(isolated_env):
    rej = client.post(
        "/api/receipts/analyze",
        json={"sample_id": "neg_01_restaurant_menu", "auto_save": False},
    )
    assert rej.status_code == 200
    assert rej.json()["record"]["guardrail"]["is_receipt"] is False

    save_rej = client.post("/api/receipts/save", json={"receipt_id": "neg_01_restaurant_menu"})
    assert save_rej.status_code == 400

    # Lưu hóa đơn nhập tay / CSV trực tiếp vào workspace
    manual = client.post(
        "/api/receipts/save",
        json={"store": "Whole Foods Market", "date": "2026-12-04", "extracted_total_cents": 8642},
    )
    assert manual.status_code == 200
    saved_rec = manual.json()["saved_receipt"]["record"]
    assert saved_rec["store"] == "Whole Foods Market"
    assert saved_rec["date"] == "2026-12-04"
    assert saved_rec["totals"]["extracted_total"] == 8642


def test_plain_text_receipt_analyze_works(isolated_env):
    plain = "\n".join([
        "SANYU STATIONERY SHOP",
        "DATE: 2025-01-05",
        "PEN SET 2.50",
        "TOTAL 2.50",
    ])
    res = client.post(
        "/api/receipts/analyze",
        json={"filename": "plain_receipt.txt", "raw_text": plain, "auto_save": False},
    )
    assert res.status_code == 200
    assert res.json()["record"]["receipt_id"] == "plain_receipt"
    assert res.json()["saved"] is False
