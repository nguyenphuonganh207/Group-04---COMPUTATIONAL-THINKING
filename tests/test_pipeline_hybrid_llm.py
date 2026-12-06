"""Tests for Pipeline <-> Hà's hybrid item_parser LLM wiring and per-request llm_override."""
from __future__ import annotations

import builtins
import json
from pathlib import Path

from src.categorizer import llm_fallback
from src.item_parser import llm_parser
from src.pipeline.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]


def test_llm_parser_missing_key_returns_none_without_crashing(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    llm_parser._state.update({"client": None, "last_call": 0.0, "failures": 0, "disabled": False})
    assert llm_parser._call_model("Receipt input:\nCOLA 2.50") is None


def test_llm_parser_uses_rest_fallback_when_google_genai_missing(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key-123")
    monkeypatch.setenv("SMART_RECEIPT_LLM_MIN_INTERVAL", "0")
    llm_parser._state.update({"client": None, "last_call": 0.0, "failures": 0, "disabled": False})

    real_import = builtins.__import__

    def _no_google_genai(name, *args, **kwargs):
        if name == "google" or name.startswith("google."):
            raise ImportError("simulated missing google-genai")
        return real_import(name, *args, **kwargs)

    rest_calls = []

    def _fake_rest(prompt, key, timeout=25):
        rest_calls.append((prompt, key))
        return json.dumps([{"name": "COLA", "quantity": 1, "line_total": 250}])

    monkeypatch.setattr(builtins, "__import__", _no_google_genai)
    monkeypatch.setattr(llm_parser, "_call_model_rest", _fake_rest)

    out = llm_parser._call_model("Receipt input:\nCOLA 2.50")
    assert out is not None
    assert len(rest_calls) == 1
    assert rest_calls[0][1] == "test-fake-key-123"


def test_pipeline_wires_hybrid_item_parser_and_respects_llm_override(monkeypatch, tmp_path):
    monkeypatch.setenv("SMART_RECEIPT_LLM", "1")
    monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key-123")
    monkeypatch.setenv("SMART_RECEIPT_LLM_CACHE", str(tmp_path / "item_cache"))

    seen_contexts = []

    def _spy_hybrid(body_lines):
        seen_contexts.append(dict(llm_parser._context))
        return llm_parser.parse_items(body_lines)

    monkeypatch.setattr(llm_parser, "parse_items_hybrid", _spy_hybrid)
    monkeypatch.setattr(llm_fallback, "CACHE_PATH", tmp_path / "cat_llm_cache.json")
    monkeypatch.setattr(llm_fallback, "_cache", {})
    cat_llm_calls = []

    def _fake_cat_llm(name, store):
        cat_llm_calls.append((name, store))
        return json.dumps({"category": "05", "confidence": 0.78, "reason": "hardware"})

    monkeypatch.setattr(llm_fallback, "_call_llm", _fake_cat_llm)

    sample = ROOT / "raw" / "box" / "X51005757346.txt"
    pipe = Pipeline()

    # 1. Hybrid ON -> invokes Hà's parse_items_hybrid WITH arbiter context + Thư's LLM categorizer
    with llm_fallback.llm_override(True):
        rec_on = pipe.process_file(sample)
    assert len(seen_contexts) == 1
    assert seen_contexts[0]["totals"] is not None
    assert seen_contexts[0]["check"] is not None
    assert len(cat_llm_calls) >= 1
    # Context must always be cleared after run
    assert llm_parser._context["totals"] is None
    assert any(it["category"] == "05" and abs(it["confidence"] - 0.78) < 1e-6 for it in rec_on["items"])

    # 2. Offline override (False) -> skips BOTH Hà's hybrid LLM and Thư's LLM categorizer
    seen_contexts.clear()
    cat_llm_calls.clear()
    with llm_fallback.llm_override(False):
        rec_off = pipe.process_file(sample)
    assert seen_contexts == []
    assert cat_llm_calls == []
    assert any(it["category"] == "Other" for it in rec_off["items"])
