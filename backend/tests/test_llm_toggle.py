"""Tests for GET /api/receipts/llm-status and per-request use_llm toggle on /analyze."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.database import init_db
from app.main import app
from app.routers import receipts
from src.categorizer import llm_fallback
from src.item_parser import llm_parser

init_db()
client = TestClient(app)


def test_llm_status_and_toggle_between_hybrid_and_offline(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("SMART_RECEIPT_LEARNED_RULES", str(tmp_path / "learned_rules.json"))
    monkeypatch.setenv("SMART_RECEIPT_LLM", "1")
    monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key-xyz")
    receipts.clear_learned_rules()
    receipts.reload_store()

    # Status endpoint reports configured & default_enabled
    status = client.get("/api/receipts/llm-status")
    assert status.status_code == 200
    s_body = status.json()
    assert s_body["configured"] is True
    assert s_body["default_enabled"] is True
    assert "item_parser" in s_body["stages"]
    assert "categorizer" in s_body["stages"]

    hybrid_calls = []

    def _spy_hybrid(body_lines):
        hybrid_calls.append(len(body_lines))
        return llm_parser.parse_items(body_lines)

    monkeypatch.setattr(llm_parser, "parse_items_hybrid", _spy_hybrid)
    monkeypatch.setattr(llm_fallback, "CACHE_PATH", tmp_path / "cat_llm_cache.json")
    monkeypatch.setattr(llm_fallback, "_cache", {})
    cat_calls = []

    def _fake_cat_llm(name, store):
        cat_calls.append(name)
        return '{"category": "05", "confidence": 0.78, "reason": "hardware"}'

    monkeypatch.setattr(llm_fallback, "_call_llm", _fake_cat_llm)

    # 1. Analyze X51005757346 with use_llm=True -> AI Hybrid (both item_parser & categorizer)
    res_ai = client.post(
        "/api/receipts/analyze",
        json={"sample_id": "X51005757346", "auto_save": False, "use_llm": True},
    )
    assert res_ai.status_code == 200, res_ai.text
    ai_body = res_ai.json()
    assert ai_body["ai_mode"] == "hybrid"
    assert len(hybrid_calls) == 1
    assert len(cat_calls) >= 1
    assert any(it["method"] == "llm_or_context" for it in ai_body["record"]["items"])
    assert not any(it["predicted_label"] == "Other" for it in ai_body["record"]["items"])

    # 2. Switch toggle to Offline (use_llm=False) -> Rule-only, DOUBLE EXT BOX is Other again!
    hybrid_calls.clear()
    cat_calls.clear()
    res_off = client.post(
        "/api/receipts/analyze",
        json={"sample_id": "X51005757346", "auto_save": False, "use_llm": False},
    )
    assert res_off.status_code == 200, res_off.text
    off_body = res_off.json()
    assert off_body["ai_mode"] == "offline"
    assert hybrid_calls == []
    assert cat_calls == []
    assert any(
        it["predicted_label"] == "Other" and it["can_edit_category"] is True
        for it in off_body["record"]["items"]
    )
