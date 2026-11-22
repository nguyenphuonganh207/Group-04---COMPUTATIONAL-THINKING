"""Tests: items with line_total == 0 are kept when the LLM answer is accepted.

Real cases: X51005663297 (unnamed 0.00 item), X51006008057 (HORSE CALENDAR 2018 0.00),
X51007262315 (4NUGGETS 1P 0.00, only in --llm all mode).
"""
from src.item_parser import llm_parser as lp


def _item(name, total, qty=1):
    return {"name": name, "quantity": qty, "unit_price": None, "line_total": total}


def _lines(*texts):
    return [{"line_index": i, "region": "BODY", "text": t, "boxes": []}
            for i, t in enumerate(texts)]


# ---------------------------------------------------------------------------
# 1. Zero-total rule item is kept when the LLM answer is accepted
# ---------------------------------------------------------------------------
def test_zero_total_rule_item_is_kept_when_llm_accepted(monkeypatch):
    """The LLM drops the 0.00 gift item; it must be added back to the final result."""
    rule = [_item("HORSE CALENDAR 2018", 0), _item("BISCUIT", 500)]
    lines = _lines("HORSE CALENDAR 2018 0.00", "BISCUIT 5.00")
    llm_answer = '[{"name": "BISCUIT", "quantity": 1, "line_total": 500}]'

    lp.set_context(None, None)
    monkeypatch.setattr(lp, "_ask", lambda _prompt: llm_answer)
    result = lp.refine_items(rule, lines)
    names = [i["name"] for i in result]
    totals = [i["line_total"] for i in result]

    assert "BISCUIT" in names
    assert 0 in totals, "zero-total item must be kept"


# ---------------------------------------------------------------------------
# 2. No phantom zero item when rule has no zero-total item
# ---------------------------------------------------------------------------
def test_no_phantom_zero_item_when_rule_has_none(monkeypatch):
    """When the rule has no 0.00 item, the result must not gain one either."""
    rule = [_item("APPLE", 150), _item("BREAD", 300)]
    lines = _lines("APPLE 1.50", "BREAD 3.00")
    llm_answer = '[{"name": "APPLE", "quantity": 1, "line_total": 150}, {"name": "BREAD", "quantity": 1, "line_total": 300}]'

    lp.set_context(None, None)
    monkeypatch.setattr(lp, "_ask", lambda _prompt: llm_answer)
    result = lp.refine_items(rule, lines)
    zero_items = [i for i in result if i["line_total"] == 0]

    assert zero_items == [], "no zero-total item should appear"


# ---------------------------------------------------------------------------
# 2b. Phantom zero item with a weak name is NOT added back
# ---------------------------------------------------------------------------
def test_weak_name_zero_item_is_not_carried_back(monkeypatch):
    """A rule item with line_total 0 and a weak name (numbers/codes only)
    must be silently dropped — it is a rule artefact, not a real product."""
    # Rule produces a 0.00 item whose name is just a number string (weak).
    rule = [_item("1 2", 0), _item("BISCUIT", 500)]
    lines = _lines("1 2 0.50 0.00 1.00", "BISCUIT 5.00")
    llm_answer = '[{"name": "BISCUIT", "quantity": 1, "line_total": 500}]'

    lp.set_context(None, None)
    monkeypatch.setattr(lp, "_ask", lambda _prompt: llm_answer)
    result = lp.refine_items(rule, lines)
    zero_items = [i for i in result if i["line_total"] == 0]

    assert zero_items == [], "phantom zero item with weak name must not appear"


# ---------------------------------------------------------------------------
# 3. Zero item already in `restored` is not duplicated
# ---------------------------------------------------------------------------
def _fake_check_exact(total):
    def check(items, totals):
        ok = sum(i["line_total"] for i in items) == totals["extracted_total"]
        return {"status": "OK" if ok else "NEEDS_REVIEW"}
    return check


def test_zero_item_in_restored_is_not_duplicated(monkeypatch):
    """If the arbiter already restored a 0-total item, the zero-carry-over
    logic must not add a second copy."""
    rule = [_item("FREE GIFT", 0), _item("ITEM A", 1000), _item("ITEM B", 500)]
    lines = _lines("FREE GIFT 0.00", "ITEM A 10.00", "ITEM B 5.00")
    # LLM drops FREE GIFT and ITEM B — arbiter restores both via _dropped_rule_items
    llm_answer = '[{"name": "ITEM A RENAMED", "quantity": 1, "line_total": 1000}]'

    lp.set_context({"extracted_total": 1500}, _fake_check_exact(1500))
    try:
        monkeypatch.setattr(lp, "_ask", lambda _prompt: llm_answer)
        result = lp.refine_items(rule, lines)
    finally:
        lp.set_context(None, None)

    zero_items = [i for i in result if i["line_total"] == 0]
    assert len(zero_items) == 1, f"expected exactly 1 zero-total item, got {len(zero_items)}"

