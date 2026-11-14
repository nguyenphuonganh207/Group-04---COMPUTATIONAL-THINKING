import re

from .money import to_cents

# Price at the end of a line. It may follow the "RM" currency marker and may be
# followed by a tax or service code of up to 3 letters (e.g. "2.60 S", "150.00 SVC").
PRICE_AT_END = re.compile(r"(?:\bRM\s*)?(-?\d+\.\d{2})\s*[A-Za-z]{0,3}\s*$")
# Optional quantity at the start of a line (e.g. "2 x ").
QTY_AT_START = re.compile(r"^\s*(\d+)\s*[xX]\s+")
# Lines about tax, discount, rounding, cash, change or totals are not items.
SKIP_LINE = re.compile(
    r"\b(?:GST|TAX|VAT|SST|DISCOUNT|ROUNDING|CASH|CHANGE"
    r"|(?:SUB\s*-?\s*)?(?:TOTAL|TTL))\b",
    re.IGNORECASE,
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

# A box whose whole text is a price, e.g. "2.60".
PRICE_BOX = re.compile(r"^-?\d+\.\d{2}$")

def _text_with_price_last(line: dict):
    """Rebuild the line text with the rightmost price box moved to the end.

    Used as a fallback when the line text does not end with a price.
    Boxes to the right of the price (e.g. a "*" marker or a tax code) are
    dropped because they are not part of the item name.
    Return None if the line has no price box.
    """
    boxes = line.get("boxes") or []
    price_boxes = [b for b in boxes if PRICE_BOX.match(b.get("text", "").strip())]
    if not price_boxes:
        return None

    price_box = max(price_boxes, key=lambda b: b.get("bbox", [0])[0])
    price_x = price_box.get("bbox", [0])[0]

    left_boxes = sorted(
        (b for b in boxes if b is not price_box and b.get("bbox", [0])[0] < price_x),
        key=lambda b: b.get("bbox", [0])[0],
    )
    return " ".join([b.get("text", "") for b in left_boxes] + [price_box["text"]])

def parse_items(lines: list):
    """Parse all BODY lines into a list of item dicts.

    Each line is a dict: {"line_index", "region", "text", "boxes"}.
    Lines outside the BODY region are ignored.
    """
    items = []
    for line in lines:
        if line.get("region") != "BODY":
            continue

        text = line.get("text", "")
        item = parse_item(text)

        # Fallback: look for a separate price box on the same line.
        if item is None and not SKIP_LINE.search(text):
            rebuilt = _text_with_price_last(line)
            if rebuilt:
                item = parse_item(rebuilt)

        if item:
            items.append(item)
    return items