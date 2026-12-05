import re
from decimal import Decimal
from .money import to_cents

# Price at the end of a line. It may follow the "RM" currency marker and may be
# followed by a tax or service code (e.g. "2.60 S", "150.00 SVC", "2.40 T1").
PRICE_AT_END = re.compile(
    r"(?:\bRM\s*)?(-\d+\.\d{2}|\d+\.\d{2}-?)"
    r"\s*(?:[A-Za-z]{0,3}|[A-Za-z]{1,3}\d{1,2}|\$|\^)\s*$"
)
# Optional quantity at the start of a line (e.g. "2 x "). At most 3 digits, so a
# barcode followed by an X is not read as a quantity.
QTY_AT_START = re.compile(r"^\s*(\d{1,3})\s*[xX]\s+")
# Lines about tax, discount, rounding, cash, change or totals are not items.
# Also skipped: count lines ("TOT QTY: 9", "ITEM COUNT: 3"), discount code lines
# ("DIS10"), pump lines that start with the litres ("39.54 LITRE PUMP # 07") and
# summary lines that start with QTY ("QTY 1 7.50"). Their numbers are not prices.
# A fuel item line such as "FUELSAVE 95 22.73 LITRE PUMP # 02 RM 50.00 C" is kept.
SKIP_LINE = re.compile(
    r"\b(?:GST|TAX|VAT|SST|DISCOUNT|ROUNDING|CASH|CHANGE"
    r"|(?:SUB\s*-?\s*)?(?:TOTAL|TTL)|STTL"
    r"|TOT\s*QTY|ITEM\s+(?:COUNT|QTY|PROMO)|ITEM\s*PR(?:I\s*)?\s*CE|PERIOD\s+OFFER"
    r"|SVC\s+CHG|MDS\s+CHARGE|BALANCE\s+(?:BEFORE|AFTER)|DIS\d+"
    r"|CASH\s+PROMOTION|TOTAL\s+SAVING|TENDER|POINTS?\s+REDEEM(?:ED)?"
    r"|CREDIT\s+CARD|DEBIT\s+CARD|REBATE|SVC[\s_]+CHARGE"
    r"|SUB\s*[-]?\s*(?:TOTA[L\[|]?|IOTA[L\[|]?)|SUATOTA[L\]]|IOTAL)(?!\w)"
    r"|\bTOTA\s*[\[]\s+(?=\d)"
    r"|^\s*@\s*\d*\s*[xX]?\b"
    r"|^\s*QTY\s*:?\s*\d"
    r"|^\s*[\d.]+\s+LITRES?\s+PUMP\b",
    re.IGNORECASE,
)

# Tokens that can be a unit price inside an item line: "10.00" or "RM33.90".
UNIT_TOKEN = re.compile(r"^(?:RM)?(\d+\.\d{2})$", re.IGNORECASE)
# Tokens that can be a quantity: "2", "0.9", "12.00", "1.250" (at most 3 decimals;
# "1.5000" is a unit price). They are only used when quantity * unit price equals
# the printed line total.
QTY_TOKEN = re.compile(r"^\d+(?:\.\d{1,3})?$")
QTY_X_BEFORE = re.compile(r"^[Xx](\d+)$")  # "X1"
QTY_X_AFTER = re.compile(r"^(\d+)[Xx]$")  # "1X"
QTY_STAR_PREFIX = re.compile(r"^(\d+(?:\.\d+)?)\*(.*)$")  # "15*BAG"
QTY_GLUED = re.compile(r"^(\d+(?:\.\d+)?)([A-Za-z]{2,})$")  # "4BOTOL"
NEGATIVE_TOKEN = re.compile(r"^-(\d+\.\d{2})$")  # "-28.90" (a discount inside the line)
# Leftover numbers and symbols at the end of a name after quantity and unit price are removed.
TRAILING_JUNK = re.compile(r"^[\d.,@*/xX]+$")


def _amount(quantity: Decimal, unit_price: int) -> int:
    """quantity * unit_price rounded to a whole unit (cent)."""
    return int((quantity * unit_price).to_integral_value())

def _plain_number(value: Decimal):
    """Return an int for whole quantities and a float otherwise."""
    return int(value) if value == value.to_integral_value() else float(value)

def _quantity_candidates(tokens: list):
    """Yield (index, quantity, replacement_token) from right to left.

    replacement_token is what remains of the token after the quantity is
    taken out of it (e.g. "BAG" for "15*BAG"); None means drop the token.
    """
    for j in range(len(tokens) - 1, -1, -1):
        token = tokens[j]
        if QTY_TOKEN.match(token):
            yield j, Decimal(token), None
            continue
        for pattern in (QTY_X_BEFORE, QTY_X_AFTER):
            m = pattern.match(token)
            if m:
                yield j, Decimal(m.group(1)), None
                break
        else:
            m = QTY_STAR_PREFIX.match(token)
            if m:
                yield j, Decimal(m.group(1)), (m.group(2) or None)
                continue
            m = QTY_GLUED.match(token)
            if m:
                yield j, Decimal(m.group(1)), m.group(2)


def _match_qty_unit(tokens: list, line_total: int, explicit_qty=None):
    """Find a quantity and unit price whose product equals line_total.

    The arithmetic check keeps this safe: tokens are only taken out of the
    name when quantity * unit_price equals the printed line total.
    Return (quantity, unit_price, remaining_tokens) or None.
    """
    unit_indexes = [i for i, t in enumerate(tokens) if UNIT_TOKEN.match(t)]
    for u in reversed(unit_indexes):
        unit = to_cents(UNIT_TOKEN.match(tokens[u]).group(1))
        without_unit = tokens[:u] + tokens[u + 1:]

        if explicit_qty is not None:  # "2 x NAME 2.60 5.20"
            if _amount(Decimal(explicit_qty), unit) == line_total:
                return Decimal(explicit_qty), unit, without_unit
            continue

        for j, qty, replacement in _quantity_candidates(tokens):
            if j == u or qty <= 0 or _amount(qty, unit) != line_total:
                continue
            remaining = list(tokens)
            remaining[u] = None
            remaining[j] = replacement
            return qty, unit, [t for t in remaining if t]

        if unit == line_total:  # "NAME 8.90 8.90": unit price printed twice
            return Decimal(1), unit, without_unit
    return None

def _strip_leading_numbers(name: str):
    """Remove leading digit-only tokens from a name.

    Long product codes are removed and prevent a nearby leading number from
    being interpreted as a quantity.
    """
    tokens = name.split()
    has_long_numeric_code = any(
        re.fullmatch(r"[A-Z]?\d{8,}-?", token, re.IGNORECASE) for token in tokens
    )

    removed = []
    removed_code = False
    while len(tokens) > 1:
        if re.fullmatch(r"[A-Z]\d{8,}-?", tokens[0], re.IGNORECASE):
            tokens.pop(0)
            removed_code = True
        elif tokens[0].isdigit():
            removed.append(tokens.pop(0))
        else:
            break

    remaining = " ".join(tokens)
    only_one = removed == ["1"] and any(ch.isalpha() for ch in remaining)
    if not removed:
        return (remaining if removed_code else name), None
    if _is_weak_name(remaining) and not only_one:
        return (remaining if removed_code else name), None

    first = removed[0]
    quantity = (
        int(first)
        if len(first) <= 2 and int(first) > 0 and not has_long_numeric_code
        else None
    )
    return " ".join(tokens), quantity

def _split_qty_unit(tokens: list, line_total: int, explicit_qty=None):
    """Like _match_qty_unit, and also accepts a discount printed inside the line.

    "10 IB-RDM 28.90 -28.90 260.10": 10 * 28.90 - 28.90 = 260.10.
    """
    found = _match_qty_unit(tokens, line_total, explicit_qty)
    if found:
        return found
    negatives = [t for t in tokens if NEGATIVE_TOKEN.match(t)]
    if negatives:
        adjustment = sum(-to_cents(NEGATIVE_TOKEN.match(t).group(1)) for t in negatives)
        without = [t for t in tokens if not NEGATIVE_TOKEN.match(t)]
        return _match_qty_unit(without, line_total - adjustment, explicit_qty)
    return None


# Noise at the end of a name: long barcodes, symbols, a lone 1, or bracketed tax codes.
TRAILING_NOISE = re.compile(
    r"^(?:\d{8,}|[@*#^]+|1|E|\[(?:SR|ZRL?|TX|[TSE])\])$", re.IGNORECASE
)
_TRAILING_AT_UNIT = re.compile(r"^(?:SET|PCS?|UNIT|EA|BOX|PKT)$", re.IGNORECASE)


def _strip_trailing_noise(name: str) -> str:
    tokens = name.split()
    while len(tokens) > 1:
        if TRAILING_NOISE.match(tokens[-1]):
            tokens.pop()
        elif len(tokens) > 2 and tokens[-2] == "@" and _TRAILING_AT_UNIT.match(tokens[-1]):
            tokens.pop()
            tokens.pop()
        else:
            break
    clean = " ".join(tokens)
    return name if _is_weak_name(clean) else clean


def _expand_star_tokens(tokens: list) -> list:
    """Split 'unit*qty' or 'qty*unit' tokens (e.g. '7.90*3') for arithmetic matching."""
    expanded = []
    for token in tokens:
        if "*" in token:
            parts = token.split("*", 1)
            left, right = parts[0], parts[1]
            if (UNIT_TOKEN.match(left) and QTY_TOKEN.match(right)) or (
                QTY_TOKEN.match(left) and UNIT_TOKEN.match(right)
            ):
                expanded.extend([left, right])
                continue
        expanded.append(token)
    return expanded

def parse_item(text: str):
    """Parse one BODY line. Return an item dict, or None if the line is not an item."""
    if SKIP_LINE.search(text):
        return None

    # Normalize OCR spaces around decimal dots (e.g. '42 .80' -> '42.80').
    text = re.sub(r"(\d)\s*\.\s*(\d{2})\b", r"\1.\2", text)
    # A spaced comma is treated as a decimal separator only when it ends the price.
    text = re.sub(
        r"(?<![\d,])(\d+)\s+,\s*(\d{2})(?=\s*(?:[A-Za-z]{1,3}\d{1,2}|[A-Za-z]{0,3})\s*$)",
        r"\1.\2",
        text,
    )
    text = re.sub(
        r"(?<![\d,])(\d+),\.(\d{2})(?=\s*(?:\^|[A-Za-z]{0,3}|\$)?\s*$)",
        r"\1.\2",
        text,
    )
    m = PRICE_AT_END.search(text)
    if not m:
        return None  # no price at the end of the line

    line_total = to_cents(m.group(1))
    rest = text[: m.start()]

    quantity = 1
    explicit_qty = None
    q = QTY_AT_START.match(rest)
    if q:
        explicit_qty = int(q.group(1))
        quantity = explicit_qty
        rest = rest[q.end():]

    unit_price = None
    name = rest.strip()
    split = _split_qty_unit(_expand_star_tokens(rest.split()), line_total, explicit_qty)
    if split:
        qty, unit_price, tokens = split
        quantity = _plain_number(qty)  # confirmed by arithmetic, always kept
        while tokens and TRAILING_JUNK.match(tokens[-1]):
            tokens.pop()
        if tokens:  # the name is replaced only when a real name is left
            name = " ".join(tokens)

    name, leading_quantity = _strip_leading_numbers(name)
    name = _strip_trailing_noise(name)
    if leading_quantity is not None and explicit_qty is None and split is None:
        quantity = leading_quantity  # nothing else says how many: use the leading number

    if not name or (line_total == 0 and _is_weak_name(name)):
        return None

    return {
        "name": name,
        "quantity": quantity,
        # unit_price is set only when quantity * unit_price equals line_total.
        # With one price per line, it stays None so the quantity is never
        # multiplied twice.
        "unit_price": unit_price,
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

# Label words that are not product names (e.g. "LG12 - 24 X QTY(S) :").
NOISE_WORDS = {"QTY", "PCS", "PKT", "SVC"}

def _is_weak_name(name: str) -> bool:
    """True when a name has no real word (3 or more letters, not a label word).

    Examples: "8970669 1 X", "$4.40 1", "LG12 - 24 X QTY(S) :".
    """
    words = re.findall(r"[A-Za-z]{3,}", name)
    return not any(w.upper() not in NOISE_WORDS for w in words)


def _is_description_line(text: str) -> bool:
    return (
        bool(text.strip())
        and not SKIP_LINE.search(text)
        and not _is_weak_name(text)
        and parse_item(text) is None
    )


def _rebuild_split_cents_price(text: str):
    match = re.search(
        r"(?<!\d)(\d+)\s+(\d{2})(?=\s*[A-Za-z]{0,3}\s*$)",
        text,
    )
    if not match:
        return None

    has_product_code = bool(re.search(r"\d{5,}", text))
    name_words = re.findall(r"[A-Za-z]{2,}", text[:match.start()])
    if not has_product_code and len(name_words) < 2:
        return None

    return text[:match.start()] + f"{match.group(1)}.{match.group(2)}" + text[match.end():]


def parse_items(lines: list):
    """Parse all BODY lines into a list of item dicts.

    Each line is a dict: {"line_index", "region", "text", "boxes"}.
    Lines outside the BODY region are ignored.

    Receipts may print the item name before or after the code and price. When a
    price line has a weak name, a nearby descriptive line is used as its name.
    """
    items = []
    pending = []  # lines without a price since the last item: name candidates
    pending_item = None
    body_lines = [line for line in lines if line.get("region") == "BODY"]
    for line_index, line in enumerate(body_lines):
        text = line.get("text", "")
        item = parse_item(text)
        next_text = (
            body_lines[line_index + 1].get("text", "").strip()
            if line_index + 1 < len(body_lines)
            else ""
        )
        next_description = _is_description_line(next_text)

        if item is None and not SKIP_LINE.search(text):
            rebuilt = _rebuild_split_cents_price(text)
            if rebuilt:
                previous_description = any(not _is_weak_name(t) for t in pending)
                rebuilt_item = parse_item(rebuilt)
                if rebuilt_item and (
                    previous_description or next_description
                    or not _is_weak_name(rebuilt_item["name"])
                ):
                    item = rebuilt_item

        # Fallback: look for a separate price box on the same line.
        if item is None and not SKIP_LINE.search(text):
            rebuilt = _text_with_price_last(line)
            if rebuilt:
                item = parse_item(rebuilt)

        if item is None:
            if text.strip() and not SKIP_LINE.search(text):
                candidate = text.strip()
                if pending_item is not None and not _is_weak_name(candidate):
                    pending_item["name"] = candidate
                    items.append(pending_item)
                    pending_item = None
                    pending = []
                else:
                    pending.append(candidate)
            continue

        pending_item = None

        if _is_weak_name(item["name"]):
            candidates = [t for t in pending if not _is_weak_name(t)]
            if candidates:
                item["name"] = candidates[-1]
            elif re.search(r"\d{5,}", item["name"]) and next_description:
                pending_item = item
                pending = []
                continue
        pending = []
        items.append(item)

    return items