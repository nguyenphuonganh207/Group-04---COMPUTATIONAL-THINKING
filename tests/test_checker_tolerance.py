from src.item_parser.checker import MAX_ROUNDING_TOLERANCE, check_totals


def _items(*amounts):
    return [{"name": f"ITEM{n}", "quantity": 1, "unit_price": None, "line_total": a}
            for n, a in enumerate(amounts)]


def test_huge_rounding_does_not_hide_a_missing_item():
    # Real case: the total (32910) was read as the rounding, and one 15.00 item was missing.
    result = check_totals(_items(26010, 5400), 0, 0, 32910, [32910])
    assert result["status"] == "NEEDS_REVIEW"


def test_small_rounding_still_applies():
    result = check_totals(_items(1000), 0, 0, 5, [1005])
    assert result["status"] == "OK"
    assert "Rounding tolerance applied (5)" in result["warnings"]


def test_huge_rounding_adds_a_warning():
    result = check_totals(_items(1000), 0, 0, 32910, [1000])
    assert result["status"] == "OK"
    assert any("tolerance capped" in w for w in result["warnings"])


def test_base_tolerance_is_not_capped():
    result = check_totals(_items(1000), 0, 0, 0, [1015], base_tolerance=20)
    assert result["status"] == "OK"


def test_cap_boundary():
    assert check_totals(_items(1000), 0, 0, 50, [1000 + MAX_ROUNDING_TOLERANCE])["status"] == "OK"
    assert check_totals(_items(1000), 0, 0, 50, [1000 + MAX_ROUNDING_TOLERANCE + 1])["status"] == "NEEDS_REVIEW"