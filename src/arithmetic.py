"""Arithmetic validation stage (W1-06), called by the pipeline as
src.arithmetic.check_arithmetic(items, totals)."""
from .item_parser.checker import check_totals

def check_arithmetic(items: list, totals: dict) -> dict:
    """Check that the items add up to the receipt total.

    totals is the pipeline totals dict (tax, discount, rounding, extracted_total,
    total_candidates, ...). Returns a dict with calculated_total,
    extracted_total, status ("OK" or "NEEDS_REVIEW") and warnings.
    """
    candidates = [
        c
        for c in (totals.get("total_candidates") or [])
        if isinstance(c, int) and not isinstance(c, bool)
    ]
    extracted = totals.get("extracted_total")
    if extracted is not None and extracted not in candidates:
        candidates.insert(0, extracted)

    return check_totals(
        items,
        totals.get("tax") or 0,
        totals.get("discount") or 0,
        totals.get("rounding") or 0,
        candidates,
    )