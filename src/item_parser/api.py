from .adjustments import parse_adjustments
from .checker import check_totals
from .parser import parse_items


def run(lines: list, total_candidates: list = None) -> dict:
    """Entry point of the item parser and arithmetic check module.

    lines: line dicts {"line_index", "region", "text", "boxes"} (BODY and FOOTER).
    total_candidates: candidate totals as integers, best candidate first.

    Returns {"items": [...], "totals": {...}, "validation": {...}} following
    the shared receipt schema. Malformed input never raises; it adds a warning.
    """
    warnings = []

    clean_lines = []
    for position, line in enumerate(lines or []):
        if isinstance(line, dict):
            clean_lines.append(line)
        else:
            warnings.append(f"Line {position} skipped: not a valid line object")

    raw_candidates = list(total_candidates or [])
    candidates = [
        c for c in raw_candidates if isinstance(c, int) and not isinstance(c, bool)
    ]
    if len(candidates) != len(raw_candidates):
        warnings.append("Some total candidates skipped: not integers")

    items = parse_items(clean_lines)
    adjustments = parse_adjustments(clean_lines)
    check = check_totals(
        items,
        adjustments["tax"],
        adjustments["discount"],
        adjustments["rounding"],
        candidates,
    )
    warnings.extend(check["warnings"])

    return {
        "items": items,
        "totals": {
            "subtotal": None,  # not extracted by this module
            "tax": adjustments["tax"],
            "discount": adjustments["discount"],
            "rounding": adjustments["rounding"],
            "extracted_total": check["extracted_total"],
            "total_candidates": candidates,
            "calculated_total": check["calculated_total"],
        },
        "validation": {
            "status": check["status"],
            "warnings": warnings,
        },
    }