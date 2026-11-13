import re

from .money import to_cents
from .parser import PRICE_AT_END

TAX_LINE = re.compile(r"\b(GST|TAX|VAT|SST)\b", re.IGNORECASE)
DISCOUNT_LINE = re.compile(r"\bDISC(?:OUNT)?\b", re.IGNORECASE)
ROUNDING_LINE = re.compile(r"\bROUND(?:ING)?\b", re.IGNORECASE)
# Lines such as "SUBTOTAL (EXCL GST) 10.00" mention GST but are not tax lines.
TOTAL_WORD = re.compile(r"\b(?:SUB\s*)?TOTAL\b", re.IGNORECASE)


def parse_adjustments(lines: list) -> dict:
    """Collect tax, discount and rounding amounts (integers, smallest unit).

    Scans BODY and FOOTER lines. A line counts only if it has a price at the end.
    Discount is stored as a positive number; rounding keeps its sign.
    Missing values default to 0.
    """
    tax = 0
    discount = 0
    rounding = 0

    for line in lines:
        if line.get("region") not in ("BODY", "FOOTER"):
            continue
        text = line.get("text", "")
        if TOTAL_WORD.search(text):
            continue

        m = PRICE_AT_END.search(text)
        if not m:
            continue
        amount = to_cents(m.group(1))

        if ROUNDING_LINE.search(text):
            rounding += amount
        elif DISCOUNT_LINE.search(text):
            discount += abs(amount)
        elif TAX_LINE.search(text):
            tax += amount

    return {"tax": tax, "discount": discount, "rounding": rounding}