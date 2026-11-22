from src.item_parser import llm_parser as lp


def _fake_check(items, totals):
    """Fake arithmetic check: OK when the line totals add up to extracted_total."""
    ok = sum(i["line_total"] for i in items) == totals["extracted_total"]
    return {"status": "OK" if ok else "NEEDS_REVIEW"}


def _item(name, total):
    return {"name": name, "quantity": 1, "unit_price": None, "line_total": total}


def _restored_amounts(rule, llm, total):
    lp.set_context({"extracted_total": total}, _fake_check)
    try:
        result = lp._dropped_rule_items(rule, llm)
    finally:
        lp.set_context(None, None)
    return None if result is None else [i["line_total"] for i in result]


def test_dropped_item_is_put_back_when_the_sum_then_matches():
    # Real case: the LLM dropped the 15.00 item (and the rule parser had a 0.00 item).
    rule = [_item("MS", 1500), _item("IB-RDM", 26010), _item("AOR5058", 5400), _item("RIBBON", 0)]
    llm = [_item("IRON BASKET ROUND 27 * 25", 26010), _item("50MM PULL FLOWER RIBBON", 5400)]
    assert _restored_amounts(rule, llm, 32910) == [1500, 0]


def test_nothing_is_restored_when_the_sum_still_does_not_match():
    rule = [_item("A", 1000), _item("B", 500)]
    llm = [_item("A", 1000)]
    assert _restored_amounts(rule, llm, 99999) is None


def test_nothing_to_restore_returns_none():
    rule = [_item("A", 1000)]
    llm = [_item("A NAME FROM LLM", 1000)]
    assert _restored_amounts(rule, llm, 1000) is None


def test_discount_lines_count_in_the_sum_but_are_not_restored():
    rule = [_item("A", 1000), _item("B", 500), _item("DISC", -200)]
    llm = [_item("A", 1000)]
    assert _restored_amounts(rule, llm, 1300) == [500]