# Extra tolerance (smallest currency unit) on top of the printed rounding.
# Tuned on the dev set in week 2.
BASE_TOLERANCE = 0

# Largest part of the tolerance that may come from the printed rounding (smallest unit).
# Cash rounding is a few cents at most; a larger value is an extraction error.
MAX_ROUNDING_TOLERANCE = 10
TAX_INCLUDED_WARNING = "Prices appear to include tax (tax was not added)"

def line_amount(item: dict) -> int:
    """Amount of one item in the smallest unit.

    line_total is the number printed on the receipt, so it is preferred.
    The pipeline may derive unit_price from line_total (rounded), so
    quantity * unit_price can be off by a cent. It is used only when
    line_total is missing.
    """
    line_total = item.get("line_total")
    if line_total is not None:
        return line_total
    unit_price = item.get("unit_price")
    if unit_price is not None:
        return round(item.get("quantity", 1) * unit_price)
    return 0

def check_totals(
    items: list,
    tax: int,
    discount: int,
    rounding: int,
    total_candidates: list,
    base_tolerance: int = BASE_TOLERANCE,
) -> dict:
    """Compare the sum of the items with the total printed on the receipt.

    Two formulas are tried for each total candidate, in this order:
      1. tax added:      sum(line amounts) + tax - discount
      2. tax included:   sum(line amounts) - discount
         (the item prices already include the tax, so adding it again would
         count it twice; common on receipts with GST-inclusive prices)
    Candidates are tried in order; the first one within tolerance wins.
    Tolerance comes from the printed rounding amount (plus base_tolerance).
    calculated_total is the value of the formula that matched; when nothing
    matches it is the value of formula 1.
    """
    warnings = []
    subtotal = sum(line_amount(i) for i in items)
    tax_added = subtotal + tax - discount
    tax_included = subtotal - discount
    # A huge printed rounding (e.g. the total read as rounding) must not widen the tolerance.
    tolerance = max(min(abs(rounding), MAX_ROUNDING_TOLERANCE), base_tolerance)
    if abs(rounding) > MAX_ROUNDING_TOLERANCE:
        warnings.append(
            f"Printed rounding {rounding} is larger than {MAX_ROUNDING_TOLERANCE}; tolerance capped"
        )

    if not items:
        warnings.append("No items were parsed")
    if not total_candidates:
        warnings.append("No total candidate was found")

    for index, candidate in enumerate(total_candidates):
        for calculated, prices_include_tax in (
            (tax_added, False),
            (tax_included, True),
        ):
            difference = abs(calculated - candidate)
            if difference > tolerance or not items:
                continue
            if index > 0:
                warnings.append(f"Total candidate #{index + 1} matched the items")
            if prices_include_tax:
                warnings.append(TAX_INCLUDED_WARNING)
            if difference > 0:
                warnings.append(f"Rounding tolerance applied ({difference})")
            return {
                "extracted_total": candidate,
                "calculated_total": calculated,
                "status": "OK",
                "warnings": warnings,
            }

    return {
        "extracted_total": total_candidates[0] if total_candidates else None,
        "calculated_total": tax_added,
        "status": "NEEDS_REVIEW",
        "warnings": warnings,
    }