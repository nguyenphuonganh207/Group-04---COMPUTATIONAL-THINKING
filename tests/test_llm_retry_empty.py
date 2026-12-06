from src.item_parser import llm_parser as lp

_RULE = [{"name": "WIDGET 5.00", "quantity": 1, "unit_price": None, "line_total": 500}]
_LINES = [{"line_index": 0, "region": "BODY", "text": "WIDGET 5.00", "boxes": []}]
_GOOD = '[{"name": "WIDGET", "quantity": 1, "line_total": 500}]'


def test_retry_uses_a_hint_and_returns_the_new_answer(monkeypatch):
    seen = []

    def fake_ask(prompt):
        seen.append(prompt)
        return _GOOD

    monkeypatch.setattr(lp, "_ask", fake_ask)
    result = lp._retry_empty_answer(["WIDGET 5.00"])
    assert result and result[0]["line_total"] == 500
    assert "must not be empty" in seen[0]
    assert seen[0].index("must not be empty") < seen[0].index("Receipt input:")


def test_retry_returns_none_when_the_second_answer_is_empty_too(monkeypatch):
    monkeypatch.setattr(lp, "_ask", lambda prompt: "[]")
    assert lp._retry_empty_answer(["WIDGET 5.00"]) is None


def test_refine_items_retries_an_empty_answer(monkeypatch):
    lp.set_context(None, None)
    monkeypatch.setattr(lp, "_ask", lambda prompt: _GOOD if "must not be empty" in prompt else "[]")
    result = lp.refine_items(_RULE, _LINES)
    assert [i["name"] for i in result] == ["WIDGET"]


def test_refine_items_keeps_the_rule_items_when_the_retry_is_empty_too(monkeypatch):
    lp.set_context(None, None)
    monkeypatch.setattr(lp, "_ask", lambda prompt: "[]")
    assert lp.refine_items(_RULE, _LINES) == _RULE