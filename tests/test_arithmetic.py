from src.arithmetic import check_arithmetic

def _totals(**overrides):
    base = {
        "subtotal": None, "tax": 0, "discount": 0, "rounding": 0,
        "extracted_total": None, "total_candidates": [], "calculated_total": 0,
    }
    base.update(overrides)
    return base

def _item(line_total, quantity=1, unit_price=None):
    return {"name": "X", "quantity": quantity,
            "unit_price": unit_price, "line_total": line_total}

def test_match_ok():
    result = check_arithmetic([_item(20300)], _totals(total_candidates=[20300]))
    assert result["status"] == "OK"
    assert result["extracted_total"] == 20300

def test_mismatch_needs_review():
    # Items add up to 203.00 but the receipt says 205.00.
    result = check_arithmetic([_item(20300)], _totals(total_candidates=[20500]))
    assert result["status"] == "NEEDS_REVIEW"
    assert result["calculated_total"] == 20300

def test_line_total_preferred_over_derived_unit_price():
    items = [_item(1000, quantity=3, unit_price=333)]
    result = check_arithmetic(items, _totals(total_candidates=[1000]))
    assert result["status"] == "OK"
    assert result["calculated_total"] == 1000

def test_extracted_total_used_when_no_candidates():
    result = check_arithmetic([_item(1000)], _totals(extracted_total=1000))
    assert result["status"] == "OK"

def test_tax_and_discount_come_from_totals():
    result = check_arithmetic(
        [_item(1000)], _totals(tax=60, discount=100, total_candidates=[960])
    )
    assert result["status"] == "OK"

def test_rounding_tolerance():
    result = check_arithmetic(
        [_item(2030)], _totals(rounding=2, total_candidates=[2032])
    )
    assert result["status"] == "OK"

def test_output_keys_match_pipeline_contract():
    result = check_arithmetic([_item(100)], _totals(total_candidates=[100]))
    assert {"calculated_total", "extracted_total", "status", "warnings"} <= set(result)
    assert result["status"] in ("OK", "NEEDS_REVIEW")

def test_pipeline_import_paths():
    import src.arithmetic
    from src.item_parser import parse_items

    assert callable(parse_items)
    assert callable(src.arithmetic.check_arithmetic)

def test_prices_include_tax():
    result = check_arithmetic([_item(1000)], _totals(tax=60, total_candidates=[1000]))
    assert result["status"] == "OK"
    assert result["calculated_total"] == 1000