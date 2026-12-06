"""Tests for DEV-100 OCR decimal spacing, garbled totals, and empty-rule LLM trigger."""

from src.item_parser.llm_parser import needs_llm
from src.item_parser.parser import parse_item


def test_ocr_space_around_decimal_dot():
    item1 = parse_item("HP-Boodae Jigae 42 .80")
    assert item1 is not None
    assert item1["name"] == "HP-Boodae Jigae"
    assert item1["line_total"] == 4280

    item2 = parse_item("Cu Vr0ss Sancw Ich 8 . 39")
    assert item2 is not None
    assert item2["line_total"] == 839


def test_skip_garbled_subtotals_and_service_charge():
    for line in [
        "Sub Iotal = 33.97",
        "SubTota| 20.82",
        "Sub-Tota 42 .80",
        "Suatota] 101.25",
        "Tota [ 108.84",
        "10% Svc_Charge 4.28",
    ]:
        assert parse_item(line) is None, f"Expected None for {line!r}"


def test_needs_llm_triggers_when_rule_items_empty():
    assert needs_llm([]) is True
