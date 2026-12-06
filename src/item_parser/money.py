import re

# Accepts either a leading minus ('-11.60') or a trailing minus ('11.60-'), but not both.
_PRICE = re.compile(r"^(?:(-)|(?=\d))(\d+)\.(\d{2})(?(1)|(-?))$")

def to_cents(s: str) -> int:
    """Convert a string '2.60' to an integer 260 (smallest unit)."""
    m = _PRICE.match(s.strip())
    if not m:
        raise ValueError(f"Not a valid price: {s!r}")
    lead_sign, whole, frac, trail_sign = m.groups()
    cents = int(whole) * 100 + int(frac)
    return -cents if (lead_sign or trail_sign) else cents