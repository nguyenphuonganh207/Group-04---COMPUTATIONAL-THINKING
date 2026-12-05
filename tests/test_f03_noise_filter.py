"""F-03 tests: filtering discount/payment/zero-noise lines before COICOP."""

from src.item_parser.parser import parse_item


def test_skip_payment_and_promo_lines():
    for text in [
        "CASH PROMOTION 34.00",
        "TOTAL SAVING 5.20",
        "TENDER 50.00",
        "POINTS REDEEMED 10.00",
        "CREDIT CARD 45.00",
        "DEBIT CARD 20.00",
        "REBATE 2.50",
        "ItemPrice 12.00 YouSave 9.60",
        "ItemPr ce 10.00 YouSave 8.00",
    ]:
        assert parse_item(text) is None, f"Expected None for {text!r}"


def test_keep_real_item_containing_promotion():
    item = parse_item("GUINESS STOUT (B) PROMOTION 61.60")
    assert item is not None
    assert item["line_total"] == 6160


def test_drop_weak_zero_total_noise():
    assert parse_item("1 2 0.50 0.00") is None
    assert parse_item("4.00 0.00") is None


def test_keep_real_zero_total_item():
    item = parse_item("RED CAT FISH 0.00")
    assert item is not None
    assert item["name"] == "RED CAT FISH"
    assert item["line_total"] == 0
