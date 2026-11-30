from .adjustments import parse_adjustments
from .checker import check_totals
from .parser import parse_items

# LLM-assisted parsers (imported lazily-compatible; unused when use_llm="off")
from .llm_parser import parse_items_hybrid, parse_items_llm_all

def run(lines: list, total_candidates: list = None, use_llm: str = "off") -> dict:
    """Entry point of the item parser and arithmetic check module.

    lines: line dicts {"line_index", "region", "text", "boxes"} (BODY and FOOTER).
    total_candidates: candidate totals as integers, best candidate first.
    use_llm: LLM mode.
        "off"     - rule-based only (default, backward-compatible).
        "trigger" - hybrid: LLM fires only when the rule result looks suspicious.
        "all"     - LLM runs on every receipt (ablation / comparison mode).
        When GEMINI_API_KEY is not set, any LLM mode silently falls back to rules.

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

    # Dispatch to the right parser based on use_llm mode.
    if use_llm == "trigger":
        items = parse_items_hybrid(clean_lines)
    elif use_llm == "all":
        items = parse_items_llm_all(clean_lines)
    else:
        # Default: rule-based only ("off" or any unrecognised value).
        if use_llm not in ("off",):
            warnings.append(f"Unknown use_llm value {use_llm!r}; falling back to rule-based.")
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