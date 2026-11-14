import pytest
from item_parser.parser import parse_item

@pytest.mark.parametrize(
    "line,name,quantity,unit_price,line_total",
    [
        ("CAFE EXPRESSO 10.00 2 20.00", "CAFE EXPRESSO", 2, 1000, 2000),
        ("TAPE @ 2.50 12 30.00 SR", "TAPE", 12, 250, 3000),
        ("WHOLEMEAL 2.78 3 0 0 3 8.34", "WHOLEMEAL", 3, 278, 834),
        ("15*BAG * 24.90 373.50 SR", "BAG", 15, 2490, 37350),
        ("95550 5596 VIVID 2 11.50 23.00 SF", "95550 5596 VIVID", 2, 1150, 2300),
        ("LIQUID MEDICINE RM33.90 X1 RM33.90", "LIQUID MEDICINE", 1, 3390, 3390),
        ("0.9 3/4\" ALUMINIUM ROD 6.00 5.40 SR", "3/4\" ALUMINIUM ROD", 0.9, 600, 540),
        ("COLA 5.20 5.20", "COLA", 1, 520, 520),
        ("2 x COLA 2.60 5.20", "COLA", 2, 260, 520),
    ],
)
def test_quantity_and_unit_price_confirmed_by_arithmetic(
    line, name, quantity, unit_price, line_total
):
    assert parse_item(line) == {
        "name": name,
        "quantity": quantity,
        "unit_price": unit_price,
        "line_total": line_total,
    }

def test_numbers_not_confirmed_by_arithmetic_stay_in_the_name():
    # 2 x 10.00 is 20.00, not 25.00, so nothing is taken out of the name.
    it = parse_item("ITEM 10.00 2 25.00")
    assert it["name"] == "ITEM 10.00 2"
    assert it["quantity"] == 1 and it["unit_price"] is None
    assert it["line_total"] == 2500

def test_single_price_line_keeps_unit_price_empty():
    it = parse_item("2 x COLA 5.20")
    assert it["unit_price"] is None and it["quantity"] == 2

def test_zero_quantity_is_never_used():
    assert parse_item("FREE ITEM 0 5.00 0.00")["quantity"] == 1

def test_line_with_only_codes_and_numbers_is_still_an_item():
    # The real name is on the previous line, but the amount must not be lost.
    it = parse_item("8970669 1 X 19.00 19.00")
    assert it is not None
    assert it["line_total"] == 1900