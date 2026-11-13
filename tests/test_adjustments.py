from item_parser.adjustments import parse_adjustments


def _body(text):
    return {"region": "BODY", "text": text}


def test_tax_line():
    assert parse_adjustments([_body("GST 6% 0.39")])["tax"] == 39


def test_discount_is_positive():
    assert parse_adjustments([_body("DISCOUNT -1.00")])["discount"] == 100


def test_rounding_keeps_sign():
    assert parse_adjustments([_body("ROUNDING ADJ -0.02")])["rounding"] == -2


def test_defaults_are_zero():
    result = parse_adjustments([_body("COLA 2.60")])
    assert result == {"tax": 0, "discount": 0, "rounding": 0}


def test_total_lines_are_ignored():
    assert parse_adjustments([_body("TOTAL INCL GST 10.60")])["tax"] == 0


def test_header_lines_are_ignored():
    lines = [{"region": "HEADER", "text": "GST 6% 0.39"}]
    assert parse_adjustments(lines)["tax"] == 0


def test_tax_line_without_price_is_ignored():
    lines = [_body("GST ID: 001234567890"), _body("TAX INVOICE")]
    assert parse_adjustments(lines)["tax"] == 0


def test_multiple_tax_lines_are_summed():
    lines = [_body("GST 6% 0.39"), {"region": "FOOTER", "text": "SST 6% 0.10"}]
    assert parse_adjustments(lines)["tax"] == 49

def test_subtotal_line_mentioning_gst_is_not_tax():
    assert parse_adjustments([_body("SUBTOTAL (EXCL GST) 10.00")])["tax"] == 0