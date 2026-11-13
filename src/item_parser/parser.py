import re

from .money import to_cents

# Price at the end of a line, optionally followed by a 1-2 letter tax code (e.g. "2.60 S").
PRICE_AT_END = re.compile(r"(-?\d+\.\d{2})\s*[A-Za-z]{0,2}\s*$")
# Optional quantity at the start of a line (e.g. "2 x ").
QTY_AT_START = re.compile(r"^\s*(\d+)\s*[xX]\s+")
# Lines about tax, discount, rounding, cash or change are not items.
SKIP_LINE = re.compile(
    r"\b(GST|TAX|VAT|SST|DISCOUNT|ROUNDING|CASH|CHANGE)\b", re.IGNORECASE
)


def parse_item(text: str):
    """Parse one BODY line. Return an item dict, or None if the line is not an item."""
    if SKIP_LINE.search(text):
        return None

    m = PRICE_AT_END.search(text)
    if not m:
        return None  # no price at the end of the line

    line_total = to_cents(m.group(1))
    rest = text[: m.start()]

    quantity = 1
    q = QTY_AT_START.match(rest)
    if q:
        quantity = int(q.group(1))
        rest = rest[q.end():]

    name = rest.strip()
    if not name:
        return None

    return {
        "name": name,
        "quantity": quantity,
        # OCR gives only one price per line, so it is stored as line_total.
        # unit_price stays None to avoid multiplying by quantity twice.
        "unit_price": None,
        "line_total": line_total,
    }