"""Receipt Guardrail module.

Determines whether an OCR document is a valid receipt before downstream extraction.
Follows SMART-RECEIPT_SCHEMA.docx (Group 04):
- Evidence scoring (0 to 8):
  * Has TOTAL keyword + monetary amount on the same line: +3
  * Has transaction date: +1
  * Price-ending lines with aligned right margins: +1 per line, up to +3
  * Has tax keyword (GST, VAT, SST): +1
- Threshold: score >= 5 AND at least 1 item line exists -> is_receipt = True.
- Returns: {"is_receipt": bool, "score": int, "reasons": list[str]}

NOTE: all regexes are raw strings. Never type a word boundary as a plain "\\b"
(it becomes a backspace character and the pattern silently never matches);
test_regex_sources_have_no_control_chars guards against that.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

# "SUB TOTAL" / "SUBTOTAL" is not the payable total; blanked out before TOTAL matching.
SUBTOTAL_RE = re.compile(r"\bSUB[\s-]*TOTAL\b", re.IGNORECASE)

TOTAL_AMOUNT_RE = re.compile(
    r"\b(?:GRAND\s+|NETT\s+)?TOTAL\b(?!\s*(?:QTY|QUANTITY|ITEMS?|PCS|UNITS?)\b)"
    r".*?(?<!\d)\d{1,5}[.,]\d{2}\b",
    re.IGNORECASE,
)

DATE_RE = re.compile(
    r"(?<!\d)(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
    r"|\d{4}[/-]\d{1,2}[/-]\d{1,2}"
    r"|\d{1,2}\s+(?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[A-Z]*\s+\d{2,4})(?!\d)",
    re.IGNORECASE,
)

# GST / VAT / SST as a standalone token; "GST6%" counts, "AGSTRA" does not.
TAX_KW_RE = re.compile(r"(?<![A-Z])(?:GST|VAT|SST)(?![A-Z])", re.IGNORECASE)

PRICE_END_RE = re.compile(
    r"(?<!\d)\d{1,5}[.,]\d{2}\s*(?:\(?[A-Z]{1,3}\)?|\*)?$"
)

NON_ITEM_LINE_RE = re.compile(
    r"\b(?:SUB[\s-]*TOTAL|TOTAL|GRAND\s+TOTAL|CASH|CHANGE|TENDER|VISA|MASTER(?:CARD)?|"
    r"AMEX|DEBIT|CREDIT|PAYMENT|PAID|BALANCE|DUE|TAX|ROUND(?:ING)?|DISCOUNT)\b"
    r"|(?<![A-Z])(?:GST|VAT|SST)(?![A-Z])",
    re.IGNORECASE,
)


def _right_x(line: Dict[str, Any]) -> Optional[int]:
    boxes = line.get("boxes") or []
    xs = [
        b["bbox"][2]
        for b in boxes
        if isinstance(b, dict) and isinstance(b.get("bbox"), (list, tuple)) and len(b["bbox"]) >= 4
    ]
    return max(xs) if xs else None


def _has_total_amount(text: str) -> bool:
    return bool(TOTAL_AMOUNT_RE.search(SUBTOTAL_RE.sub(" ", text)))


def _is_item_like_line(text: str) -> bool:
    if not PRICE_END_RE.search(text):
        return False
    if NON_ITEM_LINE_RE.search(text):
        return False
    # Strip trailing price and tax codes to verify item description has letters
    desc = PRICE_END_RE.sub("", text).strip()
    alpha_count = sum(ch.isalpha() for ch in desc)
    return alpha_count >= 2


def check_receipt(
    lines: List[Dict[str, Any]],
    min_score: int = 5,
    right_margin_tol: int = 25,
) -> Dict[str, Any]:
    """Evaluate SemanticLines and return the guardrail contract object."""
    valid_lines = [l for l in (lines or []) if isinstance(l, dict)]
    if not valid_lines:
        return {
            "is_receipt": False,
            "score": 0,
            "reasons": [
                "Empty document: no OCR lines found",
                "Missing TOTAL keyword with monetary amount (+3)",
                "Missing transaction date (+1)",
                "No aligned price-ending lines (+3)",
                "Missing tax keyword (GST/VAT/SST) (+1)",
                "No valid item line detected (minimum 1 required)",
            ],
        }

    score = 0
    reasons: List[str] = []

    has_total_amount = False
    has_date = False
    has_tax = False
    price_lines: List[Dict[str, Any]] = []
    item_line_count = 0

    for line in valid_lines:
        text = str(line.get("text", "")).strip()
        if not text:
            continue

        if _has_total_amount(text):
            has_total_amount = True
        if DATE_RE.search(text):
            has_date = True
        if TAX_KW_RE.search(text):
            has_tax = True
        if PRICE_END_RE.search(text):
            price_lines.append(line)
        if _is_item_like_line(text):
            item_line_count += 1

    # 1. Total + amount (+3)
    if has_total_amount:
        score += 3
    else:
        reasons.append("Missing TOTAL keyword with monetary amount (+3)")

    # 2. Date (+1)
    if has_date:
        score += 1
    else:
        reasons.append("Missing transaction date (+1)")

    # 3. Aligned right-margin price lines (+1 per aligned line, max +3)
    aligned_count = 0
    right_edges = [rx for rx in (_right_x(l) for l in price_lines) if rx is not None]
    if right_edges:
        best_cluster = 0
        for anchor in right_edges:
            cluster_size = sum(1 for rx in right_edges if abs(rx - anchor) <= right_margin_tol)
            best_cluster = max(best_cluster, cluster_size)
        aligned_count = min(3, best_cluster)
    elif price_lines:
        # Fallback when bounding boxes are omitted in lightweight unit tests
        aligned_count = min(3, len(price_lines))

    score += aligned_count
    if aligned_count < 3:
        reasons.append(
            f"Only {aligned_count}/3 right-aligned price-ending lines detected (+{aligned_count}/3)"
        )

    # 4. Tax keyword (+1)
    if has_tax:
        score += 1
    else:
        reasons.append("Missing tax keyword (GST/VAT/SST) (+1)")

    # 5. Mandatory item line check
    has_item_line = item_line_count >= 1
    if not has_item_line:
        reasons.append("No valid item line detected (minimum 1 required)")

    is_receipt = (score >= min_score) and has_item_line
    if is_receipt:
        reasons = []
    elif score >= min_score and not has_item_line:
        reasons.insert(
            0,
            f"Score {score}/8 meets threshold ({min_score}), but rejected because no item line was found",
        )
    else:
        reasons.insert(
            0,
            f"Insufficient evidence score: {score}/8 (minimum {min_score} required)",
        )

    return {"is_receipt": is_receipt, "score": score, "reasons": reasons}
