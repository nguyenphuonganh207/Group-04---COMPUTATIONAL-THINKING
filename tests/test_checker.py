from item_parser.checker import check_totals, line_amount

def _item(line_total=None, unit_price=None, quantity=1):
    return {"name": "X", "quantity": quantity,
            "unit_price": unit_price, "line_total": line_total}

def test_match_ok():
    items = [_item(line_total=20300)]
    result = check_totals(items, 0, 0, 0, [20300])
    assert result["status"] == "OK"
    assert result["extracted_total"] == 20300

def test_mismatch_needs_review():
    # Items add up to 203.00 but the receipt says 205.00.
    items = [_item(line_total=20300)]
    result = check_totals(items, 0, 0, 0, [20500])
    assert result["status"] == "NEEDS_REVIEW"
    assert result["calculated_total"] == 20300

def test_rounding_tolerance():
    items = [_item(line_total=2030)]
    result = check_totals(items, 0, 0, 2, [2032])
    assert result["status"] == "OK"

def test_second_candidate_matches():
    items = [_item(line_total=1000)]
    result = check_totals(items, 0, 0, 0, [1500, 1000])
    assert result["status"] == "OK"
    assert result["extracted_total"] == 1000
    assert result["warnings"]

def test_no_candidates():
    result = check_totals([_item(line_total=1000)], 0, 0, 0, [])
    assert result["status"] == "NEEDS_REVIEW"
    assert result["extracted_total"] is None

def test_no_items():
    result = check_totals([], 0, 0, 0, [1000])
    assert result["status"] == "NEEDS_REVIEW"

def test_unit_price_times_quantity():
    assert line_amount(_item(unit_price=260, quantity=2)) == 520

def test_line_total_not_multiplied_again():
    assert line_amount(_item(line_total=520, quantity=2)) == 520

def test_tax_and_discount():
    items = [_item(line_total=1000)]
    result = check_totals(items, 60, 100, 0, [960])
    assert result["status"] == "OK"

def test_line_total_preferred_over_unit_price():
    # The pipeline derives unit_price = round(1000 / 3) = 333; 3 * 333 would be 999.
    assert line_amount(_item(line_total=1000, unit_price=333, quantity=3)) == 1000

def test_prices_include_tax_is_ok():
    # The items already include 0.60 GST, so the printed total is the plain sum.
    result = check_totals([_item(line_total=1000)], 60, 0, 0, [1000])
    assert result["status"] == "OK"
    assert result["calculated_total"] == 1000
    assert "Prices appear to include tax (tax was not added)" in result["warnings"]

def test_prices_include_tax_with_discount():
    result = check_totals([_item(line_total=1000)], 60, 100, 0, [900])
    assert result["status"] == "OK"
    assert result["calculated_total"] == 900

def test_tax_added_is_preferred_when_it_matches():
    result = check_totals([_item(line_total=1000)], 60, 0, 0, [1060])
    assert result["status"] == "OK"
    assert result["calculated_total"] == 1060
    assert not any("include tax" in w for w in result["warnings"])

def test_tax_included_uses_rounding_tolerance():
    result = check_totals([_item(line_total=2030)], 120, 0, 2, [2032])
    assert result["status"] == "OK"

def test_mismatch_reports_the_tax_added_value():
    result = check_totals([_item(line_total=1000)], 60, 0, 0, [5000])
    assert result["status"] == "NEEDS_REVIEW"
    assert result["calculated_total"] == 1060