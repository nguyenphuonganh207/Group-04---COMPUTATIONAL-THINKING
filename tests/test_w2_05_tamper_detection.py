"""W2-05 acceptance tests: the checker must detect intentional price tampering.

Scenario: a dishonest cashier (or attacker) modifies one item's price in the
receipt data *after* the OCR step.  The printed total on the receipt does not
change, so the arithmetic check catches the discrepancy.

These tests demonstrate that check_totals() returns NEEDS_REVIEW whenever
the sum of parsed item amounts does not match the printed total, covering the
acceptance criterion for work item W2-05 ("flag receipts where totals do not
add up so that price tampering can be detected").
"""

from item_parser.checker import check_totals


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _item(name: str, line_total: int, quantity: int = 1):
    """Build a minimal item dict the way the parser produces it."""
    return {"name": name, "quantity": quantity, "line_total": line_total, "unit_price": None}


# ---------------------------------------------------------------------------
# W2-05 Test 1: single item price inflated
#
# Original receipt: NASI LEMAK 8.00, TEH TARIK 3.50 → total 11.50 (1150 cents)
# Tampered data   : NASI LEMAK raised to 10.00         → sum = 13.50 ≠ 11.50
# ---------------------------------------------------------------------------

def test_inflated_item_price_flagged():
    """Raising one item price should make check_totals return NEEDS_REVIEW."""
    items = [
        _item("NASI LEMAK", line_total=1000),   # tampered: was 800
        _item("TEH TARIK",  line_total=350),
    ]
    printed_total = 1150   # the real total printed on the receipt
    result = check_totals(items, tax=0, discount=0, rounding=0,
                          total_candidates=[printed_total])
    assert result["status"] == "NEEDS_REVIEW", (
        "Inflated item price must be detected"
    )
    assert result["calculated_total"] == 1350   # what the tampered items add up to
    assert result["extracted_total"]  == 1150   # what the receipt says


# ---------------------------------------------------------------------------
# W2-05 Test 2: single item price deflated (discount fraud)
#
# Cashier lowers one price so a customer pays less than the receipt shows.
# Original: COFFEE 5.00 + CAKE 8.00 → total 13.00 (1300 cents)
# Tampered : COFFEE lowered to 2.00  → sum = 10.00 ≠ 13.00
# ---------------------------------------------------------------------------

def test_deflated_item_price_flagged():
    """Lowering one item price should make check_totals return NEEDS_REVIEW."""
    items = [
        _item("COFFEE", line_total=200),   # tampered: was 500
        _item("CAKE",   line_total=800),
    ]
    printed_total = 1300
    result = check_totals(items, tax=0, discount=0, rounding=0,
                          total_candidates=[printed_total])
    assert result["status"] == "NEEDS_REVIEW"
    assert result["calculated_total"] == 1000


# ---------------------------------------------------------------------------
# W2-05 Test 3: quantity inflated to overcharge
#
# Parser returns quantity=3 but only 1 unit was bought.
# Original: MINERAL WATER 1×1.50 = 1.50 → total 150 cents
# Tampered : quantity=3, so calculated total is 3×1.50 = 4.50 ≠ 1.50
# ---------------------------------------------------------------------------

def test_inflated_quantity_flagged():
    """Inflated quantity that pushes the sum above the printed total is detected."""
    items = [
        {"name": "MINERAL WATER", "quantity": 3,
         "unit_price": 150, "line_total": None},  # tampered qty
    ]
    printed_total = 150   # receipt says 1 unit only
    result = check_totals(items, tax=0, discount=0, rounding=0,
                          total_candidates=[printed_total])
    assert result["status"] == "NEEDS_REVIEW"
    assert result["calculated_total"] == 450


# ---------------------------------------------------------------------------
# W2-05 Test 4: correct data passes (no false positive)
#
# Control case: items add up exactly → must be OK, not flagged.
# ---------------------------------------------------------------------------

def test_correct_receipt_not_flagged():
    """A receipt where items sum to the printed total must not be flagged."""
    items = [
        _item("NASI LEMAK", line_total=800),
        _item("TEH TARIK",  line_total=350),
    ]
    printed_total = 1150
    result = check_totals(items, tax=0, discount=0, rounding=0,
                          total_candidates=[printed_total])
    assert result["status"] == "OK"


# ---------------------------------------------------------------------------
# W2-05 Test 5: tampering with tax receipt (tax-added)
#
# A receipt with 6% SST: items 10.00 + SST 0.60 → total 10.60 (1060 cents).
# Attacker inflates item to 12.00 → calculated 12.60 ≠ 10.60.
# ---------------------------------------------------------------------------

def test_tampered_price_with_tax_flagged():
    """Price tampering on a tax receipt is still detected."""
    items = [_item("ELECTRONICS", line_total=1200)]  # tampered: was 1000
    result = check_totals(items, tax=60, discount=0, rounding=0,
                          total_candidates=[1060])
    assert result["status"] == "NEEDS_REVIEW"
    assert result["calculated_total"] == 1260   # 12.00 + 0.60 SST


# ---------------------------------------------------------------------------
# W2-05 Test 6: small tampering within rounding tolerance is NOT flagged
#
# This is a known limitation: if the tampered amount is ≤ tolerance (usually
# 0–10 cents), the check cannot distinguish it from cash rounding.
# Document this as a limitation, not a bug.
# ---------------------------------------------------------------------------

def test_small_tamper_within_tolerance_is_not_flagged():
    """Tampering smaller than the rounding tolerance cannot be detected.

    This is an acknowledged limitation documented in the project README.
    The tolerance exists to handle legitimate cash rounding (e.g. 0.01–0.05 RM).
    """
    # Receipt total rounds to 1000; item is actually 995 — 5 cent difference.
    # Rounding on the receipt is 5 cents → tolerance = 5.
    items = [_item("SNACK", line_total=995)]
    result = check_totals(items, tax=0, discount=0, rounding=5,
                          total_candidates=[1000])
    # Cannot detect: difference (5) == tolerance (5) → passes as OK.
    assert result["status"] == "OK"   # limitation, not a bug

