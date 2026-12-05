import pytest
from item_parser.parser import parse_item, parse_items

def test_quantity_2x():
    it = parse_item("2 x COLA 5.20")
    assert it == {"name": "COLA", "quantity": 2,
                  "unit_price": None, "line_total": 520}

def test_default_quantity_is_1():
    it = parse_item("COLA 2.60")
    assert it["quantity"] == 1 and it["line_total"] == 260

@pytest.mark.parametrize(
    "line, expected",
    [
        ("BAJA STEAK 6 , 95", 695),
        ("400108116809 BTS COTTON FLOOR 2 8 ,99 R", 899),
    ],
)
def test_spaced_comma_decimal_price_at_line_end(line, expected):
    item = parse_item(line)

    assert item is not None
    assert item["line_total"] == expected

def test_comma_inside_quantity_text_is_not_normalized_as_a_price():
    item = parse_item("Paradlsc Whitc Winc 1 , 14.69 14.69")

    assert item is not None
    assert item["name"] == "Paradlsc Whitc Winc"
    assert item["line_total"] == 1469

def test_price_line_can_take_name_from_following_body_line():
    texts = [
        "9503119 35811 59 99",
        "PS4-ASSASSINS CREED IV: BLACK",
        "ITEM TAX 3.90",
        "8676046 10012 29 99",
        "PS4-KNACK",
        "30.00 DISCOUNT",
        "ITEM TAX 1.95",
    ]
    lines = [{"region": "BODY", "text": text, "boxes": []} for text in texts]

    items = parse_items(lines)

    assert [(item["name"], item["line_total"]) for item in items] == [
        ("PS4-ASSASSINS CREED IV: BLACK", 5999),
        ("PS4-KNACK", 2999),
    ]

def test_price_line_with_code_but_no_name_is_not_emitted():
    lines = [{"region": "BODY", "text": "9503119 35811 59 99", "boxes": []}]

    assert parse_items(lines) == []

def test_split_cents_are_rebuilt_only_for_a_code_line_with_a_nearby_name():
    lines = [
        {"region": "BODY", "text": "9503119 35811 59 99", "boxes": []},
        {"region": "BODY", "text": "PS4-ASSASSINS CREED IV: BLACK", "boxes": []},
    ]

    items = parse_items(lines)

    assert [(item["name"], item["line_total"]) for item in items] == [
        ("PS4-ASSASSINS CREED IV: BLACK", 5999),
    ]

def test_split_cents_without_a_code_and_name_are_not_parsed():
    lines = [{"region": "BODY", "text": "COLA 59 99", "boxes": []}]

    assert parse_items(lines) == []

def test_spaced_cents_price_with_descriptive_name_is_rebuilt():
    lines = [{"region": "BODY", "text": "B HOT COFFEE E 7 50", "boxes": []}]

    items = parse_items(lines)

    assert len(items) == 1
    assert items[0]["line_total"] == 750

@pytest.mark.parametrize(
    "line, expected",
    [
        ("MISSION Mild SALSA 453G 3,.00^", 300),
        ("Otv 81.00 ea 4.00^", 400),
    ],
)
def test_caret_suffixed_ocr_prices(line, expected):
    item = parse_item(line)

    assert item is not None
    assert item["line_total"] == expected

def test_weak_numeric_item_without_long_code_is_kept():
    lines = [{"region": "BODY", "text": "4 3.50 14.00", "boxes": []}]

    items = parse_items(lines)

    assert len(items) == 1 and items[0]["line_total"] == 1400

def test_name_keeps_unit_text():
    assert parse_item("MILK 1L 6.50")["name"] == "MILK 1L"

def test_standalone_e_tax_marker_is_removed_from_item_name():
    item = parse_item("HOT COFFEE E 3.20")

    assert item is not None
    assert item["name"] == "HOT COFFEE"

    # A final E inside a product name is not a standalone marker.
    assert parse_item("COFFEE 3.20")["name"] == "COFFEE"

@pytest.mark.parametrize("line", ["GST 6% 0.39", "ROUNDING 0.01", "CASH 20.00"])
def test_non_item_lines_skipped(line):
    assert parse_item(line) is None

def test_line_without_price():
    assert parse_item("COLA") is None

def test_empty_line():
    assert parse_item("") is None

def test_trailing_tax_code():
    it = parse_item("COLA 2.60 S")
    assert it["name"] == "COLA" and it["line_total"] == 260

def test_trailing_alphanumeric_tax_code():
    it = parse_item("TODD GRLS APPAR 400898406210 2.40 T1")
    assert it is not None
    assert it["name"] == "TODD GRLS APPAR"
    assert it["quantity"] == 1 and it["line_total"] == 240

def test_trailing_dollar_currency_symbol():
    item = parse_item("WOx PERF-BRS MS 5.00 $")

    assert item is not None
    assert item["name"] == "WOx PERF-BRS MS"
    assert item["line_total"] == 500

def test_price_without_name():
    assert parse_item("2 x 5.20") is None

def test_cashew_is_not_cash_line():
    assert parse_item("CASHEW NUTS 5.00")["line_total"] == 500

def test_service_charge_code_suffix():
    it = parse_item("1 HH GUINESS 12 GLASSES 150.00 SVC")
    assert it["line_total"] == 15000

def test_rm_prefix_is_not_part_of_name():
    it = parse_item("CARLSBERG CAN 320ML RM5.60 S")
    assert it["name"] == "CARLSBERG CAN 320ML"
    assert it["line_total"] == 560

def test_rm_inside_a_word_is_kept():
    assert parse_item("FIRM TOFU 5.60")["name"] == "FIRM TOFU"

@pytest.mark.parametrize(
    "line",
    ["SUBTTL 155.70", "SUB TOTAL 32.60", "SUB-TOTAL 32.60",
     "TOTAL 32.60", "GRAND TOTAL 32.60", "TTL 10.00"],
)
def test_total_lines_are_not_items(line):
    assert parse_item(line) is None

@pytest.mark.parametrize(
    "line",
    [
        "TOT QTY: 9 106.10",
        "TOT QTY: 13 48.00",
        "ITEM COUNT: 3 ITEM QTY: 4.00",
        "DIS10 1 * 0.00 0.00",
        "39.54 LITRE PUMP # 07 39.54",
    ],
)
def test_count_code_and_pump_lines_are_skipped(line):
    assert parse_item(line) is None

def test_product_named_litre_is_still_an_item():
    assert parse_item("FRESH MILK 1 LITRE 6.50")["line_total"] == 650

def test_product_named_pump_is_still_an_item():
    assert parse_item("SOAP PUMP 5.00")["line_total"] == 500

def test_discount_line_with_a_negative_amount_is_still_an_item():
    # It lowers the total, so the arithmetic check needs it.
    assert parse_item("DISC 10.00% -5.59")["line_total"] == -559

def test_barcode_before_x_is_not_a_quantity():
    it = parse_item("9555339300051 X 1 45.00 S")
    assert it["quantity"] == 1 and it["line_total"] == 4500

@pytest.mark.parametrize("line", ["QTY 1 7.50", "QTY: 3 12.00"])
def test_quantity_summary_lines_are_skipped(line):
    assert parse_item(line) is None

def test_confirmed_quantity_is_kept_when_the_name_is_only_numbers():
    it = parse_item("4 3.50 14.00")
    assert it["quantity"] == 4 and it["unit_price"] == 350
    assert it["line_total"] == 1400

@pytest.mark.parametrize(
    "line,total",
    [
        ("FUELSAVE 95 22.73 LITRE PUMP # 02 RM 50.00 C", 5000),
        ("V-POWER 97 11.54 LITRE PUMP #01 RM 30.00 A", 3000),
    ],
)
def test_fuel_item_line_with_pump_text_is_an_item(line, total):
    assert parse_item(line)["line_total"] == total


def test_leading_product_code_is_removed_from_the_name():
    it = parse_item("5551 FERNLEAF FULL CRM MILK RM40.95 S")
    assert it["name"] == "FERNLEAF FULL CRM MILK" and it["quantity"] == 1


def test_leading_number_is_the_quantity_when_nothing_else_says_so():
    it = parse_item("3 HERBAL TEA / BARLI MADU 6.00 SR")
    assert it["name"] == "HERBAL TEA / BARLI MADU" and it["quantity"] == 3

def test_leading_quantity_and_product_code_are_both_removed():
    it = parse_item("1 217 TAU HU DON THIT CHI 9.90 SR")
    assert it["name"] == "TAU HU DON THIT CHI" and it["quantity"] == 1

def test_name_that_is_a_number_and_a_short_word_is_kept():
    assert parse_item("7 UP 2.50")["name"] == "7 UP"

def test_confirmed_quantity_wins_over_the_leading_number():
    it = parse_item("2 SS EZL A4 CYBER MIX COLOR PAPER 100'S8 008 1 X 8.90 8.90 S")
    assert it["quantity"] == 1 and it["name"].startswith("SS EZL")

@pytest.mark.parametrize(
    "line,name",
    [
        ("CN PEAR 000004023432 5.50", "CN PEAR"),
        ("CHEESE SLICE 1 RM12.60", "CHEESE SLICE"),
        ("TOAST (B) - CHEESE *# 1 RM9.45 ST", "TOAST (B) - CHEESE"),
        ('FOMEC"S LUCKY BLESSINGS @101.89', 'FOMEC"S LUCKY BLESSINGS'),
    ],
)
def test_noise_at_the_end_of_a_name_is_removed(line, name):
    assert parse_item(line)["name"] == name

def test_leading_one_is_removed_even_from_a_one_letter_name():
    it = parse_item("1 D 5.00 SR")
    assert it["name"] == "D" and it["quantity"] == 1

def test_leading_number_before_long_product_code_is_not_quantity():
    item = parse_item("15 JUNIORS 050580820 5.99")

    assert item["name"] == "JUNIORS"
    assert item["quantity"] == 1

def test_leading_alphanumeric_product_code_is_removed():
    item = parse_item("S000843074 Athletic Shoe 55.00")

    assert item["name"] == "Athletic Shoe"
    assert item["quantity"] == 1

def test_leading_quantity_before_alphanumeric_product_code_is_not_quantity():
    item = parse_item("15 S000843074 JUNIORS 5.99")

    assert item["name"] == "JUNIORS"
    assert item["quantity"] == 1

def test_short_product_code_at_name_start_is_preserved():
    item = parse_item("SA-107 FILTER 5.00")

    assert item["name"] == "SA-107 FILTER"