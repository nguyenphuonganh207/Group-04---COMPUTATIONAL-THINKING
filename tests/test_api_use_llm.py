"""Tests for the use_llm parameter added to item_parser.api.run().

These tests verify that:
  1. use_llm="off" (default) keeps backward-compatible behaviour.
  2. use_llm="trigger" calls parse_items_hybrid instead of parse_items.
  3. use_llm="all" calls parse_items_llm_all.
  4. An unknown use_llm value adds a warning and falls back to rule-based.
  5. The signature accepts total_candidates as before (no regression).

LLM functions are mocked so these tests run offline with no API key.
"""

from unittest.mock import patch, MagicMock

import pytest

from src.item_parser.api import run


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

BODY_LINE = {"line_index": 0, "region": "BODY", "text": "ITEM A   5.00", "boxes": []}
FOOTER_LINE = {"line_index": 1, "region": "FOOTER", "text": "TOTAL  5.00", "boxes": []}
ALL_LINES = [BODY_LINE, FOOTER_LINE]

FAKE_RULE_ITEM = {"name": "ITEM A", "quantity": 1, "line_total": 500}
FAKE_HYBRID_ITEM = {"name": "Item A (hybrid)", "quantity": 1, "line_total": 500}
FAKE_LLM_ALL_ITEM = {"name": "Item A (llm_all)", "quantity": 1, "line_total": 500}


# ---------------------------------------------------------------------------
# Test 1: default (use_llm="off") calls parse_items only
# ---------------------------------------------------------------------------

def test_use_llm_off_calls_rule_parser():
    """run() with use_llm='off' (default) must call parse_items, not hybrid."""
    with patch("src.item_parser.api.parse_items", return_value=[FAKE_RULE_ITEM]) as mock_rule, \
         patch("src.item_parser.api.parse_items_hybrid") as mock_hybrid, \
         patch("src.item_parser.api.parse_items_llm_all") as mock_llm_all:
        result = run(ALL_LINES)
        mock_rule.assert_called_once()
        mock_hybrid.assert_not_called()
        mock_llm_all.assert_not_called()
        assert result["items"] == [FAKE_RULE_ITEM]


# ---------------------------------------------------------------------------
# Test 2: use_llm="trigger" calls parse_items_hybrid
# ---------------------------------------------------------------------------

def test_use_llm_trigger_calls_hybrid():
    """run() with use_llm='trigger' must call parse_items_hybrid."""
    with patch("src.item_parser.api.parse_items") as mock_rule, \
         patch("src.item_parser.api.parse_items_hybrid", return_value=[FAKE_HYBRID_ITEM]) as mock_hybrid, \
         patch("src.item_parser.api.parse_items_llm_all") as mock_llm_all:
        result = run(ALL_LINES, use_llm="trigger")
        mock_hybrid.assert_called_once()
        mock_rule.assert_not_called()   # hybrid internally calls parse_items; api.py must not call it again
        mock_llm_all.assert_not_called()
        assert result["items"] == [FAKE_HYBRID_ITEM]


# ---------------------------------------------------------------------------
# Test 3: use_llm="all" calls parse_items_llm_all
# ---------------------------------------------------------------------------

def test_use_llm_all_calls_llm_all():
    """run() with use_llm='all' must call parse_items_llm_all."""
    with patch("src.item_parser.api.parse_items") as mock_rule, \
         patch("src.item_parser.api.parse_items_hybrid") as mock_hybrid, \
         patch("src.item_parser.api.parse_items_llm_all", return_value=[FAKE_LLM_ALL_ITEM]) as mock_llm_all:
        result = run(ALL_LINES, use_llm="all")
        mock_llm_all.assert_called_once()
        mock_rule.assert_not_called()
        mock_hybrid.assert_not_called()
        assert result["items"] == [FAKE_LLM_ALL_ITEM]


# ---------------------------------------------------------------------------
# Test 4: unknown use_llm value adds a warning and falls back to rule-based
# ---------------------------------------------------------------------------

def test_use_llm_unknown_adds_warning_and_falls_back():
    """run() with an unknown use_llm value must warn and fall back to rule-based."""
    with patch("src.item_parser.api.parse_items", return_value=[FAKE_RULE_ITEM]) as mock_rule, \
         patch("src.item_parser.api.parse_items_hybrid") as mock_hybrid:
        result = run(ALL_LINES, use_llm="banana")
        mock_rule.assert_called_once()
        mock_hybrid.assert_not_called()
        warnings = result["validation"]["warnings"]
        assert any("banana" in w for w in warnings), f"Expected warning about 'banana', got {warnings}"


# ---------------------------------------------------------------------------
# Test 5: total_candidates still works (no regression)
# ---------------------------------------------------------------------------

def test_total_candidates_still_accepted():
    """run() must still accept total_candidates without crashing."""
    with patch("src.item_parser.api.parse_items", return_value=[FAKE_RULE_ITEM]):
        result = run(ALL_LINES, total_candidates=[500])
        assert "totals" in result
        assert result["totals"]["total_candidates"] == [500]


# ---------------------------------------------------------------------------
# Test 6: use_llm="off" is the same as calling run() with no use_llm arg
# ---------------------------------------------------------------------------

def test_use_llm_off_is_default():
    """run() with no use_llm and use_llm='off' must produce identical items."""
    items_no_arg = None
    items_off = None

    with patch("src.item_parser.api.parse_items", return_value=[FAKE_RULE_ITEM]):
        items_no_arg = run(ALL_LINES)["items"]
    with patch("src.item_parser.api.parse_items", return_value=[FAKE_RULE_ITEM]):
        items_off = run(ALL_LINES, use_llm="off")["items"]

    assert items_no_arg == items_off
