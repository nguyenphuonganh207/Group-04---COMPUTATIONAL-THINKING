# Extra tolerance (smallest currency unit) on top of the printed rounding.
# Tuned on the dev set in week 2.
BASE_TOLERANCE = 0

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

    CalculatedTotal = sum(line amounts) + tax - discount.
    Each total candidate is tried in order; the first one within tolerance wins.
    Tolerance comes from the printed rounding amount (plus base_tolerance).
    """
    warnings = []
    calculated = sum(line_amount(i) for i in items) + tax - discount
    tolerance = max(abs(rounding), base_tolerance)

    if not items:
        warnings.append("No items were parsed")
    if not total_candidates:
        warnings.append("No total candidate was found")

    for index, candidate in enumerate(total_candidates):
        difference = abs(calculated - candidate)
        if difference <= tolerance and items:
            if index > 0:
                warnings.append(f"Total candidate #{index + 1} matched the items")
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
        "calculated_total": calculated,
        "status": "NEEDS_REVIEW",
        "warnings": warnings,
    }