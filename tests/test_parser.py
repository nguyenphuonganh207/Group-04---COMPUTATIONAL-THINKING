import pytest
from item_parser.parser import parse_item

def test_quantity_2x():
    it = parse_item("2 x COLA 5.20")
    assert it == {"name": "COLA", "quantity": 2,
                  "unit_price": None, "line_total": 520}

def test_default_quantity_is_1():
    it = parse_item("COLA 2.60")
    assert it["quantity"] == 1 and it["line_total"] == 260

def test_name_keeps_unit_text():
    assert parse_item("MILK 1L 6.50")["name"] == "MILK 1L"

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