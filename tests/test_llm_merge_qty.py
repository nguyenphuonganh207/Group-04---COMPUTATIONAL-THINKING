"""Tests: _merge keeps the rule-confirmed quantity when unit_price is set.

Real case: Gardenia delivery invoices (X51006556656, X51006556738, X51006557193).
Format: DESCRIPTION | U.P | ISS | EXC | D | SALE | AMT(RM).
The rule finds SALE via arithmetic (SALE × U.P = AMT). The LLM reads ISS instead.
"""
from src.item_parser import llm_parser as lp


def _rule(name, qty, unit_price, line_total):
    return {"name": name, "quantity": qty, "unit_price": unit_price, "line_total": line_total}


def _llm(name, qty, line_total):
    return {"name": name, "quantity": qty, "line_total": line_total}


# ---------------------------------------------------------------------------
# When rule has unit_price (arithmetic-confirmed), rule quantity wins
# ---------------------------------------------------------------------------
def test_rule_quantity_wins_when_unit_price_is_confirmed():
    """LLM reads ISS=3; rule found SALE=2 via 2 × 2.13 = 4.26. Rule wins."""
    rule = [_rule("O.C. WHITE", 2, 213, 426)]   # 2 × 2.13 = 4.26, confirmed
    llm  = [_llm("O.C. WHITE", 3, 426)]          # LLM mistakenly reads ISS column
    result = lp._merge(rule, llm)
    assert result[0]["quantity"] == 2, "arithmetic-confirmed rule qty must win over LLM"
    assert result[0]["unit_price"] == 213


def test_rule_quantity_wins_for_all_gardenia_items():
    """All three O.C. items on X51006557193 get the correct SALE quantities."""
    rule = [
        _rule("O.C. WHITE", 2, 213, 426),
        _rule("WHOLEMEAL",   3, 278, 834),
        _rule("O.C JUMBO",   2, 297, 594),
    ]
    llm = [
        _llm("O.C. WHITE", 3, 426),
        _llm("WHOLEMEAL",   3, 834),
        _llm("O.C JUMBO",   3, 594),
    ]
    result = lp._merge(rule, llm)
    qtys = {i["name"]: i["quantity"] for i in result}
    assert qtys["O.C. WHITE"] == 2
    assert qtys["WHOLEMEAL"]   == 3   # ISS == SALE here, both agree
    assert qtys["O.C JUMBO"]   == 2


# ---------------------------------------------------------------------------
# When rule has NO unit_price, LLM quantity still wins (unchanged behaviour)
# ---------------------------------------------------------------------------
def test_llm_quantity_wins_when_rule_has_no_unit_price():
    """When the rule cannot confirm quantity arithmetically, LLM quantity wins."""
    rule = [_rule("BUBBLE TEA", 1, None, 1180)]   # one price on the line, no unit_price
    llm  = [_llm("BUBBLE TEA", 2, 1180)]           # LLM correctly reads '2 x 5.90'
    result = lp._merge(rule, llm)
    assert result[0]["quantity"] == 2, "LLM qty must win when rule has no unit_price"
    assert result[0]["unit_price"] is None


# ---------------------------------------------------------------------------
# When rule and LLM agree on quantity, behaviour is unchanged
# ---------------------------------------------------------------------------
def test_agreed_quantity_keeps_unit_price():
    """When both agree on quantity and rule has unit_price, unit_price is preserved."""
    rule = [_rule("MASKING TAPE", 3, 950, 2850)]
    llm  = [_llm("MASKING TAPE 2\"", 3, 2850)]
    result = lp._merge(rule, llm)
    assert result[0]["quantity"] == 3
    assert result[0]["unit_price"] == 950
    assert result[0]["name"] == 'MASKING TAPE 2"'  # LLM name wins

