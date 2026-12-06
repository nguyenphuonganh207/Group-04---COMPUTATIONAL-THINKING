"""Tests for the Report-Wrong-Label -> Unlock & Fix workflow (Demo + DB modes)."""
from __future__ import annotations

import copy
import json
import uuid

import pytest
from fastapi.testclient import TestClient

from app.database import init_db
from app.main import app
from app.routers import receipts

init_db()
client = TestClient(app)


@pytest.fixture
def demo_report_env(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("SMART_RECEIPT_LEARNED_RULES", str(tmp_path / "learned_rules.json"))
    receipts.clear_learned_rules()
    receipts.reload_store()

    rid = "REPORT_LABEL_DEMO"
    record = {
        "receipt_id": rid,
        "guardrail": {"is_receipt": True, "score": 8, "reasons": []},
        "store": "Demo Mart",
        "date": "2026-12-06",
        "items": [
            {
                "name": "AI GUESS GADGET",
                "quantity": 1,
                "unit_price": 1200,
                "line_total": 1200,
                "category": "01",
                "confidence": 0.78,
            },
            {
                "name": "BOTTLED WATER",
                "quantity": 1,
                "unit_price": 300,
                "line_total": 300,
                "category": "01",
                "confidence": 0.95,
            },
            {
                "name": "UNKNOWN MYSTERY",
                "quantity": 1,
                "unit_price": 500,
                "line_total": 500,
                "category": receipts.CATEGORY_OTHER,
                "confidence": 0.0,
            },
        ],
        "totals": {"extracted_total": 2000, "calculated_total": 2000},
        "validation": {"status": "OK", "warnings": []},
    }
    monkeypatch.setattr(receipts, "_ensure_seeded", lambda: None)
    receipts._RECORDS[rid] = copy.deepcopy(record)
    receipts._LINES[rid] = []
    receipts._LOGS[rid] = []
    receipts._INITIAL_TOTALS[rid] = receipts.category_totals(record)
    receipts._MANUAL.clear(rid)
    receipts._REPORTED_LABELS.pop(rid, None)
    receipts._WORKSPACE_IDS[:] = [rid]
    receipts._persist_state()

    yield rid, tmp_path

    receipts.clear_learned_rules()
    receipts._RECORDS.pop(rid, None)
    receipts._REPORTED_LABELS.pop(rid, None)


def _register_user(email: str) -> str:
    res = client.post(
        "/api/auth/register",
        json={"email": email, "name": "Reporter", "password": "Password123!"},
    )
    assert res.status_code == 201, res.text
    return res.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_demo_report_wrong_ai_label_fixes_item_and_preserves_cents(demo_report_env):
    rid, tmp_path = demo_report_env

    # 1. Existing /manual-label remains strictly Other-only (400 on AI/Rule items)
    blocked = client.post(
        "/api/receipts/manual-label",
        json={"receipt_id": rid, "item_index": 0, "manual_label": "05"},
    )
    assert blocked.status_code == 400

    # Verify initial method tags distinguish AI (llm_or_context) vs Rule
    initial = client.get(f"/api/receipts/{rid}").json()
    assert initial["record"]["items"][0]["method"] == "llm_or_context"
    assert initial["record"]["items"][1]["method"] == "rule"

    # 2. Report wrong AI label with learn=False -> fixes label without touching learned_rules
    res = client.post(
        "/api/receipts/report-label",
        json={
            "receipt_id": rid,
            "item_index": 0,
            "new_category": "05",
            "reason": "Hardware gadget, not food",
            "learn": False,
        },
    )
    assert res.status_code == 200, res.text
    body = res.json()

    item0 = body["record"]["items"][0]
    assert item0["predicted_label"] == "01"
    assert item0["display_label"] == "05"
    assert item0["reported_label"] == "05"
    assert item0["report_reason"] == "Hardware gadget, not food"
    assert item0["method"] == "reported"
    assert item0["needs_review"] is False
    assert body["reported_label_count"] == 1
    assert body["sum_before"] == body["sum_after"] == 2000
    assert body["category_totals"]["05"] == 1200
    assert body["category_totals"]["01"] == 300
    assert body["learned_rules_count"] == 0

    # Verify report persisted to label_reports.json and /label-reports endpoint
    reports_res = client.get("/api/receipts/label-reports")
    assert reports_res.status_code == 200
    reports = reports_res.json()["reports"]
    assert reports_res.json()["count"] >= 1
    assert reports[0]["item_name"] == "AI GUESS GADGET"
    assert reports[0]["source_method"] == "llm_or_context"
    assert reports[0]["new_category"] == "05"
    assert reports[0]["learned"] is False

    reports_file = tmp_path / "label_reports.json"
    assert reports_file.exists()
    on_disk = json.loads(reports_file.read_text(encoding="utf-8"))
    assert len(on_disk) >= 1 and on_disk[-1]["new_category"] == "05"


def test_demo_report_with_learn_and_reload_persistence(demo_report_env):
    rid, _ = demo_report_env

    # Reject invalid / Other target
    bad = client.post(
        "/api/receipts/report-label",
        json={"receipt_id": rid, "item_index": 0, "new_category": "Other"},
    )
    assert bad.status_code == 400

    res = client.post(
        "/api/receipts/report-label",
        json={
            "receipt_id": rid,
            "item_index": 0,
            "new_category": "09",
            "reason": "Recreation gadget",
            "learn": True,
        },
    )
    assert res.status_code == 200, res.text
    assert res.json()["learned_rules_count"] >= 1
    norm_key = receipts.normalize_name("AI GUESS GADGET")
    assert res.json()["learned_rules"].get(norm_key) == "09"

    # Reload store from disk and verify reported fix survives restart
    receipts.reload_store()
    reloaded = client.get(f"/api/receipts/{rid}").json()
    assert reloaded["record"]["items"][0]["display_label"] == "09"
    assert reloaded["record"]["items"][0]["method"] == "reported"
    assert reloaded["sum_before"] == reloaded["sum_after"] == 2000


def test_db_mode_report_wrong_label_audit_and_user_isolation():
    uid = uuid.uuid4().hex[:8]
    tok_alice = _register_user(f"report_alice_{uid}@example.com")
    tok_bob = _register_user(f"report_bob_{uid}@example.com")

    an = client.post(
        "/api/receipts/analyze",
        headers=_auth(tok_alice),
        json={"sample_id": "X51005757346", "auto_save": False},
    )
    assert an.status_code == 200, an.text
    draft = an.json()
    rid = draft["record"]["receipt_id"]

    # Pick a non-Other item (predicted by Rule/AI)
    auto_item = next(
        it for it in draft["record"]["items"] if it["predicted_label"] != receipts.CATEGORY_OTHER
    )
    orig_cat = auto_item["predicted_label"]
    new_cat = "09" if orig_cat != "09" else "01"

    # /manual-label must still reject non-Other items in DB mode
    blocked = client.post(
        "/api/receipts/manual-label",
        headers=_auth(tok_alice),
        json={"receipt_id": rid, "item_index": auto_item["index"], "manual_label": new_cat},
    )
    assert blocked.status_code == 400

    # /report-label fixes it, saves audit trail, and learns into Alice's DB learned_rules
    rep = client.post(
        "/api/receipts/report-label",
        headers=_auth(tok_alice),
        json={
            "receipt_id": rid,
            "item_index": auto_item["index"],
            "new_category": new_cat,
            "reason": "Misclassified by rule",
            "learn": True,
        },
    )
    assert rep.status_code == 200, rep.text
    updated = rep.json()
    fixed_item = next(it for it in updated["record"]["items"] if it["index"] == auto_item["index"])

    assert fixed_item["predicted_label"] == orig_cat
    assert fixed_item["display_label"] == new_cat
    assert fixed_item["reported_label"] == new_cat
    assert fixed_item["method"] == "reported"
    assert updated["reported_label_count"] == 1
    assert updated["sum_before"] == updated["sum_after"]
    assert updated["learned_rules_count"] >= 1

    # Verify DB audit endpoints (label-reports, snapshots, corrections)
    alice_reports = client.get("/api/receipts/label-reports", headers=_auth(tok_alice)).json()
    assert alice_reports["count"] == 1
    assert alice_reports["reports"][0]["new_category"] == new_cat
    assert alice_reports["reports"][0]["reason"] == "Misclassified by rule"
    assert alice_reports["reports"][0]["learned"] is True

    # Strict multi-user isolation: Bob sees 0 reports
    bob_reports = client.get("/api/receipts/label-reports", headers=_auth(tok_bob)).json()
    assert bob_reports["count"] == 0
    assert bob_reports["reports"] == []

    snaps = client.get(f"/api/receipts/{rid}/snapshots", headers=_auth(tok_alice)).json()
    assert any(s["trigger_event"] == "report_wrong_label" for s in snaps["snapshots"])
