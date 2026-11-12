import re

_PRICE = re.compile(r"^(-?)(\d+)\.(\d{2})$")


def to_cents(s: str) -> int:
    """Convert a string '2.60' to an integer 260 (smallest unit)."""
    m = _PRICE.match(s.strip())
    if not m:
        raise ValueError(f"Not a valid price: {s!r}")
    sign, whole, frac = m.groups()
    cents = int(whole) * 100 + int(frac)
    return -cents if sign else cents