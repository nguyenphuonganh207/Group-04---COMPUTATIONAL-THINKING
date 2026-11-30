"""Tests for trailing minus price format (e.g. '11.60-', '0.02-')."""

import pytest

from src.item_parser.adjustments import parse_adjustments
from src.item_parser.money import to_cents
from src.item_parser.parser import parse_items


def test_to_cents_trailing_minus():
    assert to_cents("11.60-") == -1160
    assert to_cents("0.02-") == -2
    assert to_cents("-11.60") == -1160
    assert to_cents("11.60") == 1160


def test_to_cents_rejects_double_minus():
    with pytest.raises(ValueError):
        to_cents("-11.60-")


def test_parse_items_trailing_minus_discount():
    lines = [
        {"region": "BODY", "text": "GDN MC H/W ENC ROM 5.90 S"},
        {"region": "BODY", "text": "P3 KDP G HW 4@12 11.60-"},
    ]
    items = parse_items(lines)
    assert len(items) == 2
    assert items[1]["name"] == "P3 KDP G HW 4@12"
    assert items[1]["line_total"] == -1160


def test_parse_adjustments_trailing_minus_rounding():
    lines = [{"region": "FOOTER", "text": "ROUNDING 0.02-"}]
    adj = parse_adjustments(lines)
    assert adj["rounding"] == -2
