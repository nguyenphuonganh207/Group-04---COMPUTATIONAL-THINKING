"""NORMALIZE NUMBERS AND LETTERS OF OCR FILES

MAIN RULE BASED ON GROUP SCHEMA:

* Only fixes OCR mistakes (O/o→0, l/I→1, S→5, B→8) INSIDE token that looks like numbers.
  Normal words ("COLA", "F&P", "PHARMACY") and product names ("10S") will not be changed.
* Delete blank spaces, change all comma to dot (``2,60`` -> ``2.60``,
  ``1,234.50`` -> ``1234.50``).
* Money will be saved at the smallest unit (``2.60`` -> ``260``) to avoid floating point numbers.
"""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Optional

#: OCR popular mistakes
CONFUSABLE_TO_DIGIT = {"O": "0", "o": "0", "l": "1", "I": "1", "S": "5", "B": "8"}

_DIGITS = "0123456789"
_CONF_CLASS = "".join(CONFUSABLE_TO_DIGIT)  # "OolISB"
_CURRENCY = r"(?:RM|MYR|SGD|USD|S\$|\$)"

_NUMLIKE_RE = re.compile(
    rf"^(?P<sign>-)?(?P<cur>{_CURRENCY})?(?P<body>[0-9{_CONF_CLASS}.,]+)$"
)
_INTERIOR_RUN_RE = re.compile(rf"(?<=[0-9])([{_CONF_CLASS}]+)(?=[0-9])")
_MONEY_AFTER_FIX_RE = re.compile(r"\d[\d.,]*[.,]\d{2}")
_THOUSANDS_RE = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?")
_DECIMAL_COMMA_RE = re.compile(r"\d+,\d{2}")
_WRAP_RE = re.compile(r"^(?P<lead>[(\[*#:@]*)(?P<core>.*?)(?P<trail>[)\]*:;,%]*)$")
_ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\ufeff"), None)


def _unify_separators(body: str) -> str:
    """Standardize decimal; body only has numbers, and ',' '.' """
    if _THOUSANDS_RE.fullmatch(body):  # 1,234.50 / 1,234,567
        return body.replace(",", "")
    if _DECIMAL_COMMA_RE.fullmatch(body):  # 2,60
        return body.replace(",", ".")
    return body


def fix_numeric_token(token: str) -> str:
    """Fix OCR mistakes only if it looks like numbers.

    >>> fix_numeric_token("2.6O")
    '2.60'
    >>> fix_numeric_token("25.4S")
    '25.45'
    >>> fix_numeric_token("COLA")
    'COLA'
    >>> fix_numeric_token("10S")      # This is not number
    '10S'
    """
    m = _NUMLIKE_RE.match(token)
    if not m:
        return token
    sign = m.group("sign") or ""
    cur = m.group("cur") or ""
    body = m.group("body")
    if not any(c in _DIGITS for c in body):
        return token

    letters = [c for c in body if c in CONFUSABLE_TO_DIGIT]
    if letters:
        n_digits = sum(c in _DIGITS for c in body)
        # Too many letters compared to numbers -> High possibility to be ID (ex:"BOSS.15").
        if len(letters) > n_digits:
            return token
        # First digit must be number, or mistake right before a number.
        starts_ok = body[0] in _DIGITS or (
            body[0] in CONFUSABLE_TO_DIGIT and len(body) > 1 and body[1] in _DIGITS
        )
        if not starts_ok:
            return token
        if any(c in ".," for c in body):
            # Money format: after fixing have to end with 2 decimal digits.
            candidate = "".join(CONFUSABLE_TO_DIGIT.get(c, c) for c in body)
            if not _MONEY_AFTER_FIX_RE.fullmatch(candidate):
                return token
            body = candidate
        else:
            # No decimal point: only fix digits that are BETWEEN numbers ("1O0" -> "100").
            candidate = _INTERIOR_RUN_RE.sub(
                lambda mm: "".join(CONFUSABLE_TO_DIGIT[c] for c in mm.group(1)), body
            )
            if any(c in CONFUSABLE_TO_DIGIT for c in candidate):
                return token  # "10S": keep all the token
            body = candidate

    return sign + cur + _unify_separators(body)


def _normalize_token(token: str) -> str:
    m = _WRAP_RE.match(token)
    if not m or not m.group("core"):
        return token
    return m.group("lead") + fix_numeric_token(m.group("core")) + m.group("trail")


def normalize_text(text: Optional[str]) -> str:
    """Normalize OCR string: delete useless blank space, fix number token.

    >>> normalize_text("  TOTAL   2.6O ")
    'TOTAL 2.60'
    >>> normalize_text("F&P PHARMACY")
    'F&P PHARMACY'
    """
    if text is None:
        return ""
    text = text.translate(_ZERO_WIDTH).replace("\u00a0", " ")
    return " ".join(_normalize_token(tok) for tok in text.split())


def parse_money(text: Optional[str], scale: int = 100) -> Optional[int]:
    """Change money to integer in the smallest unit, or ``None`` if cannot read.

    * ``"2.6O"`` -> 260, ``"25.4S"`` -> 2545, ``"RM 1,234.50"`` -> 123450
    * Negative numbers: ``"-2.50"``, ``"2.50-"``, ``"(2.50)"`` -> -250
    * Numbers without decimal part (``"12"``) is understood as big unit -> 1200.
    * Half-up rounding if there is more than 2 decimal digits.
    """
    if text is None:
        return None
    s = text.translate(_ZERO_WIDTH).replace("\u00a0", " ").strip()
    if not s:
        return None
    negative = False
    if s.startswith("(") and s.endswith(")"):
        negative, s = True, s[1:-1].strip()
    if s.startswith("-"):
        negative, s = True, s[1:].strip()
    if s.endswith("-"):
        negative, s = True, s[:-1].strip()
    s = re.sub(rf"^{_CURRENCY}\s*", "", s, flags=re.IGNORECASE)
    s = fix_numeric_token(s.replace(" ", ""))
    if not re.fullmatch(r"\d+(?:\.\d+)?", s):
        return None
    try:
        value = (Decimal(s) * scale).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    except InvalidOperation:  # pragma: no cover - blocked by regex
        return None
    return -int(value) if negative else int(value)
