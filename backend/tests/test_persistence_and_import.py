from fastapi.testclient import TestClient

from app.main import app
from app.routers import receipts

client = TestClient(app)


def test_health_endpoint_returns_ok():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_import_parsed_and_persistence_across_restart(monkeypatch, tmp_path):
    monkeypatch.setenv("APP_DATA_DIR", str(tmp_path))
    receipts.reload_store()

    before = client.get("/api/receipts/workspace").json()
    before_count = before["summary"]["total_receipts"]
    before_spent = before["summary"]["total_spent_cents"]

    import_res = client.post(
        "/api/receipts/import-parsed",
        json={
            "receipts": [
                {
                    "merchant": "SANYU STATIONERY SHOP",
                    "date": "2026-11-25",
                    "total": "18.24",
                    "currency": "SGD",
                    "items": ["MYSTERY GADGET 12.24", "BOTTLED WATER 6.00"],
                    "source_file": "receipt.txt",
                    "warnings": [],
                    "guardrail_status": "ACCEPTED",
                    "guardrail_score": 8,
                },
                {
                    "merchant": "MENU ONLY",
                    "date": "2026-11-25",
                    "total": "50.00",
                    "currency": "USD",
                    "items": [],
                    "source_file": "neg_01_restaurant_menu.txt",
                    "warnings": [],
                    "guardrail_status": "REJECTED",
                },
            ]
        },
    )
    assert import_res.status_code == 200
    payload = import_res.json()
    assert payload["saved_count"] == 1
    assert len(payload["skipped"]) == 1
    saved_id = payload["saved_ids"][0]

    # Verify workspace & dashboard summary immediately reflect the new receipt
    ws = payload["workspace"]
    assert ws["summary"]["total_receipts"] == before_count + 1
    assert ws["summary"]["total_spent_cents"] == before_spent + 1824

    token = client.post("/api/auth/demo").json()["access_token"]
    dash = client.get("/api/dashboard/summary", headers={"Authorization": f"Bearer {token}"}).json()
    assert dash["receipts_count"] == ws["summary"]["total_receipts"]
    assert dash["total_spent_cents"] == ws["summary"]["total_spent_cents"]

    # Update budget and correct item category (with learn=True)
    budget_res = client.post("/api/receipts/budgets", json={"monthly_total_cents": 250000})
    assert budget_res.status_code == 200
    corr_res = client.post(
        "/api/receipts/correct",
        json={"receipt_id": saved_id, "item_index": 0, "new_category": "09", "learn": True},
    )
    assert corr_res.status_code == 200

    # Simulate full backend restart by reloading store from APP_DATA_DIR
    receipts.reload_store()
    after_restart = client.get("/api/receipts/workspace").json()
    reloaded_ids = [r["record"]["receipt_id"] for r in after_restart["receipts"]]
    assert saved_id in reloaded_ids
    assert after_restart["budgets"]["monthly_total_cents"] == 250000
    assert after_restart["learned_rules"]

    reloaded_rec = next(
        r["record"] for r in after_restart["receipts"] if r["record"]["receipt_id"] == saved_id
    )
    assert reloaded_rec["items"][0]["category"] == "09"
