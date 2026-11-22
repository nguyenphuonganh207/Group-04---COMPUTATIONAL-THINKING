"""Tests for the hybrid parser. The model is replaced by a fake, so no network is used."""
import json
import pytest
from src.item_parser import llm_parser

def make_lines(texts):
    return [{"line_index": i, "region": "BODY", "text": t, "boxes": []} for i, t in enumerate(texts)]

NAME_AFTER = ["8239 1 15.00", '11" DRILL BIT SET G-D2', "8240 3 9.50 28.50", 'MASKING TAPE 2"']
GOOD_ANSWER = json.dumps([
    {"name": '11" DRILL BIT SET G-D2', "quantity": 1, "line_total": 1500},
    {"name": 'MASKING TAPE 2"', "quantity": 3, "line_total": 2850},
])

@pytest.fixture(autouse=True)
def clean_state(monkeypatch, tmp_path):
    monkeypatch.setenv("SMART_RECEIPT_LLM_CACHE", str(tmp_path / "cache"))
    llm_parser.STATS.clear()
    llm_parser.REJECTS.clear()
    llm_parser.CHANGES.clear()
    llm_parser._state.update({"client": None, "last_call": 0.0, "failures": 0, "disabled": False})

def fake_model(monkeypatch, answer):
    calls = []

    def _fake(prompt):
        calls.append(prompt)
        return answer

    monkeypatch.setattr(llm_parser, "_call_model", _fake)
    return calls

def test_clean_names_do_not_trigger_the_llm():
    items = [{"name": "COLA", "quantity": 1, "unit_price": None, "line_total": 260}]
    assert not llm_parser.needs_llm(items)

@pytest.mark.parametrize("name", ["", "8239 1 15.00", "SR: GUN", "SR I00100000056-PORK",
                                  "SCISSOR G/FISH *S", "AIR ADAPTOR @ 1", "9556641320027 CHOCOLATE",
                                  "NOS", "BTL", "1. LED 11 SIGNAL", "29#SAMURAI SPRAY PAINT", "B1 GREEN TEA",
                                  "SB01 SUSHI YELLOW", ":PEARL", "1 MEAT + 3 VEGE"])
def test_suspicious_names_trigger_the_llm(name):
    assert llm_parser.needs_llm([{"name": name, "quantity": 1, "unit_price": None, "line_total": 100}])

def test_answer_with_same_amounts_fixes_names_and_quantities(monkeypatch):
    fake_model(monkeypatch, GOOD_ANSWER)
    items = llm_parser.parse_items_hybrid(make_lines(NAME_AFTER))
    assert [(i["name"], i["quantity"], i["line_total"]) for i in items] == [
        ('11" DRILL BIT SET G-D2', 1, 1500), ('MASKING TAPE 2"', 3, 2850)]
    assert llm_parser.STATS["accepted"] == 1

def test_unit_price_is_kept_only_when_the_quantity_is_unchanged(monkeypatch):
    fake_model(monkeypatch, GOOD_ANSWER)
    items = llm_parser.parse_items_hybrid(make_lines(NAME_AFTER))
    assert items[1]["unit_price"] == 950  # 3 x 9.50 confirmed by the rules and the LLM
    assert items[0]["unit_price"] is None

def test_changed_amounts_are_rejected(monkeypatch):
    bad = json.dumps([{"name": "X", "quantity": 1, "line_total": 1500},
                      {"name": "Y", "quantity": 1, "line_total": 2900}])
    fake_model(monkeypatch, bad)
    items = llm_parser.parse_items_hybrid(make_lines(NAME_AFTER))
    assert [i["line_total"] for i in items] == [1500, 2850]
    assert items[0]["name"] == "8239 1"  # rule-based result is untouched
    assert llm_parser.STATS["rejected_amounts"] == 1 and llm_parser.REJECTS

def test_invented_words_are_rejected(monkeypatch):
    bad = json.dumps([{"name": "GOLDEN HAMMER", "quantity": 1, "line_total": 1500},
                      {"name": 'MASKING TAPE 2"', "quantity": 3, "line_total": 2850}])
    fake_model(monkeypatch, bad)
    items = llm_parser.parse_items_hybrid(make_lines(NAME_AFTER))
    assert items[0]["name"] == "8239 1"
    assert llm_parser.STATS["rejected_names"] == 1

@pytest.mark.parametrize("answer", ["not json", "{}", '[{"name": "A"}]', None])
def test_bad_answers_fall_back_to_the_rules(monkeypatch, answer):
    fake_model(monkeypatch, answer)
    items = llm_parser.parse_items_hybrid(make_lines(NAME_AFTER))
    assert [i["line_total"] for i in items] == [1500, 2850]
    assert items[0]["name"] == "8239 1"

def test_second_run_uses_the_cache(monkeypatch):
    calls = fake_model(monkeypatch, GOOD_ANSWER)
    llm_parser.parse_items_hybrid(make_lines(NAME_AFTER))
    llm_parser.parse_items_hybrid(make_lines(NAME_AFTER))
    assert len(calls) == 1
    assert llm_parser.STATS["cache_hit"] == 1

def test_llm_is_switched_off_after_repeated_failures(monkeypatch):
    calls = fake_model(monkeypatch, None)
    for n in range(5):  # a different receipt each time, so the cache cannot help
        llm_parser.parse_items_hybrid(make_lines([f"{n} 1 15.00", "SOME NAME", f"{n}1 2 9.50 19.00", "OTHER NAME"]))
    assert len(calls) == llm_parser.MAX_CONSECUTIVE_FAILURES

def test_negative_items_stay_as_the_rules_found_them(monkeypatch):
    lines = make_lines(["8239 1 15.00", "SOME NAME", "PROMO -2.00"])
    rule_items = llm_parser.parse_items(lines)
    assert any(i["line_total"] < 0 for i in rule_items)
    fake_model(monkeypatch, json.dumps([{"name": "SOME NAME", "quantity": 1, "line_total": 1500}]))
    items = llm_parser.refine_items(rule_items, lines)
    assert [i["line_total"] for i in items] == [1500, -200]

def test_prompt_contains_the_receipt_lines():
    prompt = llm_parser.build_prompt(["A 1.00", "B 2.00"])
    assert prompt.rstrip().endswith("Receipt output:") and "A 1.00\nB 2.00" in prompt

JUNK_LINES = ["COLA 2.60", "PP - 14X20 0.04", "PP - 14X20 0.04", "TEA 3.00"]

def test_llm_may_drop_a_junk_amount_that_is_printed(monkeypatch):
    rule_items = llm_parser.parse_items(make_lines(JUNK_LINES))
    assert sorted(i["line_total"] for i in rule_items) == [4, 4, 260, 300]
    answer = json.dumps([{"name": "COLA", "quantity": 1, "line_total": 260},
                         {"name": "TEA", "quantity": 1, "line_total": 300}])
    fake_model(monkeypatch, answer)
    # amounts 4 and 4 are rules-only; the LLM amounts 260 and 300 are printed, so the answer is accepted
    items = llm_parser.refine_items(rule_items, make_lines(JUNK_LINES))
    assert sorted(i["line_total"] for i in items) == [260, 300]
    assert llm_parser.STATS["amounts_changed"] == 1 and llm_parser.CHANGES

def test_llm_may_add_a_printed_amount_the_rules_missed(monkeypatch):
    lines = make_lines(["COLA 2.60", "STAR 1 0.00 1.00 *"])
    rule_items = llm_parser.parse_items(lines)
    answer = json.dumps([{"name": "COLA", "quantity": 1, "line_total": 260},
                         {"name": "STAR", "quantity": 1, "line_total": 100}])
    fake_model(monkeypatch, answer)
    items = llm_parser.refine_items([i for i in rule_items if i["line_total"] == 260], lines)
    assert sorted(i["line_total"] for i in items) == [100, 260]

def test_amount_that_is_not_printed_is_rejected(monkeypatch):
    lines = make_lines(["COLA 2.60", "TEA 3.00"])
    rule_items = llm_parser.parse_items(lines)
    answer = json.dumps([{"name": "COLA", "quantity": 1, "line_total": 260},
                         {"name": "TEA", "quantity": 1, "line_total": 295}])  # 2.95 is not printed
    fake_model(monkeypatch, answer)
    items = llm_parser.refine_items(rule_items, lines)
    assert sorted(i["line_total"] for i in items) == [260, 300]
    assert llm_parser.STATS["rejected_amounts"] == 1

def test_empty_answer_is_rejected(monkeypatch):
    lines = make_lines(["COLA 2.60", "TEA 3.00"])
    rule_items = llm_parser.parse_items(lines)
    fake_model(monkeypatch, "[]")
    assert llm_parser.refine_items(rule_items, lines) == rule_items

from src.item_parser import llm_parser as _lp

def _fake_check(items, totals):
    """Fake arithmetic check: OK when the line totals add up to extracted_total."""
    ok = sum(i["line_total"] for i in items) == totals["extracted_total"]
    return {"status": "OK" if ok else "NEEDS_REVIEW"}

def _plain_item(name, total):
    return {"name": name, "quantity": 1, "unit_price": None, "line_total": total}

def test_arbiter_rule_wins_when_only_rule_adds_up():
    rule = [_plain_item("A", 2200), _plain_item("B", 1880)]
    llm = [_plain_item("A", 2075), _plain_item("B", 1774)]  # amounts from the tax-exclusive column
    _lp.set_context({"extracted_total": 4080}, _fake_check)
    try:
        assert _lp._rule_wins_by_total(rule, llm) is True
    finally:
        _lp.set_context(None, None)

def test_arbiter_keeps_llm_when_rule_does_not_add_up():
    rule = [_plain_item("A", 2200), _plain_item("JUNK", 4)]
    llm = [_plain_item("A", 2200)]
    _lp.set_context({"extracted_total": 2200}, _fake_check)
    try:
        assert _lp._rule_wins_by_total(rule, llm) is False
    finally:
        _lp.set_context(None, None)

def test_arbiter_does_nothing_without_context():
    _lp.set_context(None, None)
    assert _lp._rule_wins_by_total([_plain_item("A", 100)], [_plain_item("A", 200)]) is False

def test_arbiter_survives_a_failing_check():
    def broken(items, totals):
        raise ValueError("boom")

    _lp.set_context({"extracted_total": 100}, broken)
    try:
        assert _lp._rule_wins_by_total([_plain_item("A", 100)], [_plain_item("A", 200)]) is False
    finally:
        _lp.set_context(None, None)