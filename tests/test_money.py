import pytest
from item_parser.money import to_cents


def test_normal_price():
    assert to_cents("2.60") == 260


def test_small_price():
    assert to_cents("0.05") == 5


def test_negative_price():
    assert to_cents("-1.00") == -100


def test_large_price():
    assert to_cents("1234.50") == 123450


def test_spaces_are_ignored():
    assert to_cents(" 5.20 ") == 520


@pytest.mark.parametrize("bad", ["abc", "2.6", "2", "", "2,60"])
def test_invalid_raises(bad):
    with pytest.raises(ValueError):
        to_cents(bad)