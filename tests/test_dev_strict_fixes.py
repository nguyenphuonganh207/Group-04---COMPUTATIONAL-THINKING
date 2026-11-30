"""Tests for DEV-driven strict accuracy improvements in parser.py and llm_parser.py."""

from src.item_parser.llm_parser import needs_llm
from src.item_parser.parser import parse_item


def test_star_unit_price_times_qty():
    item = parse_item("DOLE PINEAPPLE PCS 7.90*3 23.70 Z")
    assert item is not None
    assert item["name"] == "DOLE PINEAPPLE PCS"
    assert item["quantity"] == 3
    assert item["line_total"] == 2370


def test_strip_trailing_bracketed_tax_code():
    item = parse_item("WONDER CHEESE FIRMING CREAM EAC [SR] 69.90")
    assert item is not None
    assert item["name"] == "WONDER CHEESE FIRMING CREAM EAC"
    assert item["line_total"] == 6990


def test_strip_trailing_caret():
    item = parse_item("FREEMAN BK/CH 60Z ^ 22.44")
    assert item is not None
    assert item["name"] == "FREEMAN BK/CH 60Z"
    assert item["line_total"] == 2244


def test_strip_trailing_at_unit():
    item = parse_item("50MM X 3PCS 'TAKKA' K.A PADLOCK @ SET 80.00")
    assert item is not None
    assert item["name"] == "50MM X 3PCS 'TAKKA' K.A PADLOCK"
    assert item["line_total"] == 8000


def test_needs_llm_triggers_on_department_code():
    assert needs_llm([{"name": "DPT.05", "quantity": 1, "line_total": 14900}]) is True
