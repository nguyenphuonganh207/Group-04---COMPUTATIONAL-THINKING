"""End-to-end tests verifying ERD DB persistence and multi-user isolation.

All non-demo accounts read and write exclusively to the 8 ERD tables:
  users, budgets, learned_rules, receipts, receipt_payloads,
  receipt_items, ground_truth_snapshots, correction_logs.
The demo account continues to use the demo workspace without polluting user DB data.
"""
from __future__ import annotations

import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database import SessionLocal, init_db
from app.main import app
from app.models import (
    Budget,
    Category,
    CorrectionLog,
    GroundTruthSnapshot,
    LearnedRule,
    Receipt,
    ReceiptItem,
    ReceiptPayload,
)

init_db()
client = TestClient(app)


def _register_user(email: str, name: str = "Test User", password: str = "Secret123!") -> tuple[str, dict]:
    res = client.post(
        "/api/auth/register",
        json={"email": email, "name": name, "password": password},
    )
    assert res.status_code == 201, res.text
    body = res.json()
    return body["access_token"], body["user"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_real_user_starts_with_empty_db_workspace_while_demo_has_samples():
    uid = uuid.uuid4().hex[:8]
    token_a, _ = _register_user(f"user_a_{uid}@example.com", "User A")
    demo_token = client.post("/api/auth/demo").json()["access_token"]

    ws_a = client.get("/api/receipts/workspace", headers=_auth(token_a))
    assert ws_a.status_code == 200
    assert ws_a.json()["summary"]["total_receipts"] == 0
    assert ws_a.json()["receipts"] == []

    ws_demo = client.get("/api/receipts/workspace", headers=_auth(demo_token))
    assert ws_demo.status_code == 200
    assert ws_demo.json()["summary"]["total_receipts"] >= 3


def test_full_erd_lifecycle_and_user_isolation():
    uid = uuid.uuid4().hex[:8]
    token_a, user_a = _register_user(f"alice_{uid}@example.com", "Alice")
    token_b, user_b = _register_user(f"bob_{uid}@example.com", "Bob")
    user_a_uuid = uuid.UUID(user_a["id"])

    # 1. Analyze draft (auto_save=False) -> writes Receipt + ReceiptPayload + ReceiptItem in DB
    an = client.post(
        "/api/receipts/analyze",
        headers=_auth(token_a),
        json={"sample_id": "X51005757346", "auto_save": False},
    )
    assert an.status_code == 200, an.text
    draft = an.json()
    assert draft["saved"] is False
    rid_a = draft["record"]["receipt_id"]
    assert draft["record"]["save_mode"] == "draft"

    # Draft is NOT in workspace list yet, but IS in DB
    ws_before = client.get("/api/receipts/workspace", headers=_auth(token_a)).json()
    assert ws_before["summary"]["total_receipts"] == 0

    # User B cannot access User A's draft receipt
    forbidden = client.get(f"/api/receipts/{rid_a}", headers=_auth(token_b))
    assert forbidden.status_code == 404

    # 2. Check ReceiptPayload endpoint
    payload_res = client.get(f"/api/receipts/{rid_a}/payload", headers=_auth(token_a))
    assert payload_res.status_code == 200
    assert payload_res.json()["raw_text"]
    assert len(payload_res.json()["semantic_lines"]) > 0
    assert len(payload_res.json()["ocr_boxes"]) > 0

    # 3. Edit & Save draft with manual_label on an Other item -> GroundTruthSnapshot + CorrectionLog + LearnedRule
    other_item = next(
        it for it in draft["record"]["items"] if it["predicted_label"] == "Other"
    )
    save_res = client.post(
        "/api/receipts/save",
        headers=_auth(token_a),
        json={
            "receipt_id": rid_a,
            "store": "MR. D.I.Y. EDITED",
            "date": "2026-12-04",
            "manual_labels": {str(other_item["index"]): "05"},
        },
    )
    assert save_res.status_code == 200, save_res.text
    saved_data = save_res.json()
    assert saved_data["summary"]["total_receipts"] == 1
    assert saved_data["saved_receipt"]["saved"] is True
    assert saved_data["saved_receipt"]["record"]["store"] == "MR. D.I.Y. EDITED"
    assert saved_data["saved_receipt"]["record"]["is_user_edited"] is True
    assert saved_data["saved_receipt"]["record"]["edit_count"] >= 1

    # Verify GroundTruthSnapshot & CorrectionLog via API
    snaps = client.get(f"/api/receipts/{rid_a}/snapshots", headers=_auth(token_a)).json()
    assert snaps["count"] == 1
    assert snaps["snapshots"][0]["trigger_event"] == "save_with_edits"
    assert "store" in snaps["snapshots"][0]["edited_fields"]

    corrs = client.get(f"/api/receipts/{rid_a}/corrections", headers=_auth(token_a)).json()
    assert corrs["count"] >= 2
    assert any(c["field_name"] == "manual_category" and c["triggered_rule_update"] for c in corrs["corrections"])

    # 4. Cross-receipt learning for User A via DB learned_rules (and NOT leaked to User B!)
    an2_a = client.post(
        "/api/receipts/analyze",
        headers=_auth(token_a),
        json={"sample_id": "X51007103641", "auto_save": True},
    )
    assert an2_a.status_code == 200
    items2_a = an2_a.json()["record"]["items"]
    matched_a = next(it for it in items2_a if "DOUBLE EXT BOX" in it["name"].upper())
    assert matched_a["predicted_label"] == "05"
    assert matched_a["method"] == "learned"

    # User B analyzes the exact same receipt -> should NOT inherit User A's private learned rule
    an2_b = client.post(
        "/api/receipts/analyze",
        headers=_auth(token_b),
        json={"sample_id": "X51007103641", "auto_save": True},
    )
    assert an2_b.status_code == 200
    items2_b = an2_b.json()["record"]["items"]
    matched_b = next(it for it in items2_b if "DOUBLE EXT BOX" in it["name"].upper())
    assert matched_b["predicted_label"] == "Other"

    # 5. Budgets stored per-user in `budgets` table
    b_res = client.post(
        "/api/receipts/budgets",
        headers=_auth(token_a),
        json={"monthly_total_cents": 320000, "category_code": "05", "amount_cents": 45000},
    )
    assert b_res.status_code == 200
    assert b_res.json()["budgets"]["monthly_total_cents"] == 320000
    assert b_res.json()["budgets"]["by_category_cents"]["05"] == 45000

    # User B still has default budgets
    ws_b = client.get("/api/receipts/workspace", headers=_auth(token_b)).json()
    assert ws_b["budgets"]["monthly_total_cents"] == 150000

    # 6. Dashboard summary reads from DB for User A
    dash_a = client.get("/api/dashboard/summary", headers=_auth(token_a)).json()
    assert dash_a["receipts_count"] == 2
    assert dash_a["budget_left_cents"] == 320000 - dash_a["total_spent_cents"]

    # 7. Verify all 9 ERD tables (including categories) have persisted rows in DB
    with SessionLocal() as db:
        assert len(db.scalars(select(Category)).all()) >= 10
        assert len(db.scalars(select(Receipt).where(Receipt.user_id == user_a_uuid)).all()) == 2
        assert len(db.scalars(select(ReceiptPayload).join(Receipt).where(Receipt.user_id == user_a_uuid)).all()) == 2
        assert len(db.scalars(select(ReceiptItem).join(Receipt).where(Receipt.user_id == user_a_uuid)).all()) > 0
        assert len(db.scalars(select(Budget).where(Budget.user_id == user_a_uuid)).all()) == 2
        assert len(db.scalars(select(LearnedRule).where(LearnedRule.user_id == user_a_uuid)).all()) >= 1
        assert len(db.scalars(select(GroundTruthSnapshot).where(GroundTruthSnapshot.user_id == user_a_uuid)).all()) == 1
        assert len(db.scalars(select(CorrectionLog).join(Receipt).where(Receipt.user_id == user_a_uuid)).all()) >= 2

    # 7b. Verify categories API & workspace category + date filtering
    cats_res = client.get("/api/receipts/categories", headers=_auth(token_a)).json()
    assert len(cats_res["categories"]) >= 10
    ws_filtered = client.get(
        "/api/receipts/workspace?category=05&date_from=2026-12-01&date_to=2026-12-31",
        headers=_auth(token_a),
    ).json()
    assert ws_filtered["summary"]["total_receipts"] == 1
    assert ws_filtered["receipts"][0]["record"]["receipt_id"] == rid_a

    # 8. Export CSV & Manual Labels & Clear Learned Rules & Delete Receipt
    csv_res = client.get("/api/receipts/export-csv", headers=_auth(token_a))
    assert csv_res.status_code == 200
    assert "MR. D.I.Y. EDITED" in csv_res.text

    ml_export = client.get("/api/receipts/manual-labels/export", headers=_auth(token_a)).json()
    assert ml_export["count"] == 1

    clr = client.post("/api/receipts/clear-learned", headers=_auth(token_a))
    assert clr.status_code == 200
    assert clr.json()["learned_rules_count"] == 0

    del_res = client.delete(f"/api/receipts/workspace/{rid_a}", headers=_auth(token_a))
    assert del_res.status_code == 200
    assert del_res.json()["summary"]["total_receipts"] == 1
