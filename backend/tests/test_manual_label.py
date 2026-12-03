import copy

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import receipts

client = TestClient(app)


@pytest.fixture
def manual_label_receipt(monkeypatch):
    receipt_id = "MANUAL_LABEL_TEST"
    record = {
        "receipt_id": receipt_id,
        "guardrail": {"is_receipt": True, "score": 8, "reasons": []},
        "store": "Test Market",
        "date": "2026-11-21",
        "items": [
            {"name": "MYSTERY ITEM", "quantity": 1, "unit_price": 1500,
             "line_total": 1500, "category": receipts.CATEGORY_OTHER, "confidence": 0.0},
            {"name": "BOTTLED WATER", "quantity": 1, "unit_price": 500,
             "line_total": 500, "category": "01", "confidence": 0.9},
        ],
        "totals": {"extracted_total": 2000, "calculated_total": 2000},
        "validation": {"status": "OK", "warnings": []},
    }
    previous_record = receipts._RECORDS.get(receipt_id)
    previous_log = receipts._LOGS.get(receipt_id)
    previous_totals = receipts._INITIAL_TOTALS.get(receipt_id)
    previous_workspace_ids = list(receipts._WORKSPACE_IDS)

    monkeypatch.setattr(receipts, "_ensure_seeded", lambda: None)
    receipts._RECORDS[receipt_id] = copy.deepcopy(record)
    receipts._LOGS[receipt_id] = []
    receipts._INITIAL_TOTALS[receipt_id] = receipts.category_totals(record)
    receipts._MANUAL.clear(receipt_id)
    if receipt_id not in receipts._WORKSPACE_IDS:
        receipts._WORKSPACE_IDS.append(receipt_id)

    yield client, receipt_id, record

    receipts._MANUAL.clear(receipt_id)
    if previous_record is None:
        receipts._RECORDS.pop(receipt_id, None)
    else:
        receipts._RECORDS[receipt_id] = previous_record
    if previous_log is None:
        receipts._LOGS.pop(receipt_id, None)
    else:
        receipts._LOGS[receipt_id] = previous_log
    if previous_totals is None:
        receipts._INITIAL_TOTALS.pop(receipt_id, None)
    else:
        receipts._INITIAL_TOTALS[receipt_id] = previous_totals
    receipts._WORKSPACE_IDS[:] = previous_workspace_ids


def _item(response_data, index):
    return response_data["record"]["items"][index]


def test_categories_endpoint_provides_other_code(manual_label_receipt):
    response = client.get("/api/receipts/categories")

    assert response.status_code == 200
    assert response.json()["other"] == receipts.CATEGORY_OTHER


def test_manual_label_updates_display_but_preserves_prediction(manual_label_receipt):
    _, receipt_id, _ = manual_label_receipt
    response = client.post("/api/receipts/manual-label", json={
        "receipt_id": receipt_id,
        "item_index": 0,
        "manual_label": "11",
    })

    assert response.status_code == 200
    item = _item(response.json(), 0)
    assert item["index"] == 0
    assert item["category"] == receipts.CATEGORY_OTHER
    assert item["predicted_label"] == receipts.CATEGORY_OTHER
    assert item["manual_label"] == "11"
    assert item["display_label"] == "11"
    assert item["method"] == "manual"
    assert item["needs_review"] is False


def test_workspace_aggregates_use_display_label_without_changing_before_totals(manual_label_receipt):
    _, receipt_id, _ = manual_label_receipt
    client.post("/api/receipts/manual-label", json={
        "receipt_id": receipt_id,
        "item_index": 0,
        "manual_label": "11",
    })

    workspace = client.get("/api/receipts/workspace").json()
    state = next(item for item in workspace["receipts"] if item["record"]["receipt_id"] == receipt_id)

    assert state["category_totals_before"] == {receipts.CATEGORY_OTHER: 1500, "01": 500}
    assert state["category_totals"] == {"11": 1500, "01": 500}
    assert workspace["reports"]["category_totals_after"]["11"] >= 1500
    assert workspace["summary"]["other_items_count"] == 0
    assert workspace["summary"]["overall_other_ratio"] == 0


def test_null_manual_label_restores_prediction(manual_label_receipt):
    _, receipt_id, _ = manual_label_receipt
    client.post("/api/receipts/manual-label", json={
        "receipt_id": receipt_id,
        "item_index": 0,
        "manual_label": "11",
    })
    response = client.post("/api/receipts/manual-label", json={
        "receipt_id": receipt_id,
        "item_index": 0,
        "manual_label": None,
    })

    assert response.status_code == 200
    item = _item(response.json(), 0)
    assert item["category"] == receipts.CATEGORY_OTHER
    assert item["manual_label"] is None
    assert item["display_label"] == receipts.CATEGORY_OTHER


@pytest.mark.parametrize("item_index, label", [
    (1, "11"),
    (0, "not-a-category"),
    (0, receipts.CATEGORY_OTHER),
    (9, "11"),
    (-1, "11"),
])
def test_manual_label_rejects_non_other_invalid_code_and_invalid_index(
    manual_label_receipt, item_index, label
):
    _, receipt_id, _ = manual_label_receipt
    response = client.post("/api/receipts/manual-label", json={
        "receipt_id": receipt_id,
        "item_index": item_index,
        "manual_label": label,
    })

    assert response.status_code == 400


def test_unknown_receipt_returns_404(manual_label_receipt):
    response = client.post("/api/receipts/manual-label", json={
        "receipt_id": "MISSING_RECEIPT",
        "item_index": 0,
        "manual_label": "11",
    })

    assert response.status_code == 404


def test_export_uses_pipeline_item_name(manual_label_receipt):
    _, receipt_id, _ = manual_label_receipt
    client.post("/api/receipts/manual-label", json={
        "receipt_id": receipt_id,
        "item_index": 0,
        "manual_label": "11",
    })

    data = client.get("/api/receipts/manual-labels/export").json()

    assert data["count"] == 1
    assert data["pairs"] == [{
        "receipt_id": receipt_id,
        "item_index": 0,
        "item_name": "MYSTERY ITEM",
        "predicted_label": receipts.CATEGORY_OTHER,
        "manual_label": "11",
    }]


def test_reanalysis_clears_previous_manual_labels(manual_label_receipt, monkeypatch):
    _, receipt_id, record = manual_label_receipt
    client.post("/api/receipts/manual-label", json={
        "receipt_id": receipt_id,
        "item_index": 0,
        "manual_label": "11",
    })
    sample = next(sample for sample in receipts.SAMPLES if (receipts.ROOT / sample["path"]).exists())
    monkeypatch.setattr(receipts._PIPELINE, "process_file", lambda path: copy.deepcopy(record))
    monkeypatch.setattr(receipts, "categorize_receipt", lambda rec: None)
    monkeypatch.setattr(receipts, "_extract_preview_lines", lambda path: [])

    response = client.post("/api/receipts/analyze", json={"sample_id": sample["id"]})

    assert response.status_code == 200
    assert response.json()["record"]["receipt_id"] == receipt_id
    assert _item(response.json(), 0)["category"] == receipts.CATEGORY_OTHER
    assert _item(response.json(), 0)["manual_label"] is None
    assert _item(response.json(), 0)["display_label"] == receipts.CATEGORY_OTHER