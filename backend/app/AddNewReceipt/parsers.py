"""Parse file .txt (1 hóa đơn) và .csv (nhiều hóa đơn)."""

import csv
import io
import math
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from .schemas import ParsedReceipt, ParseIssue

REQUIRED_COLUMNS = {"merchant", "date", "total"}
MAX_CSV_ROWS = 5000

_CURRENCY_SYMBOLS = {"$": "USD", "€": "EUR", "£": "GBP", "¥": "JPY", "₫": "VND", "đ": "VND"}

_TOTAL_RE = re.compile(
    r"(grand\s*total|amount\s*due|total|tổng\s*cộng|tổng\s*tiền|thanh\s*toán|tổng)",
    re.IGNORECASE,
)
_SKIP_TOTAL_RE = re.compile(r"sub\s*-?\s*total|tạm\s*tính", re.IGNORECASE)
_AMOUNT_RE = re.compile(r"[-+]?\d[\d.,]*")

_DATE_PATTERNS = [
    (re.compile(r"\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})\b"), "ymd"),
    (re.compile(r"\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})\b"), "dmy"),  # ưu tiên ngày/tháng
]
_TEXT_DATE_FORMATS = ["%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y"]


# ---------- Helpers ----------
def decode_bytes(raw: bytes) -> str:
    return decode_bytes_with_warning(raw)[0]


def decode_bytes_with_warning(raw: bytes) -> tuple[str, str | None]:
    for enc in ("utf-8-sig", "utf-16"):
        try:
            return raw.decode(enc), None
        except UnicodeError:
            continue
    return raw.decode("latin-1"), "Invalid UTF-8/UTF-16; decoded with latin-1 fallback"


def parse_ocr_box_text(
    content: str,
) -> tuple[str, list[dict], list[str], bool]:
    raw_lines = [(index, line) for index, line in enumerate(content.splitlines(), 1) if line.strip()]
    parsed_lines = []
    errors = []

    for line_number, raw in raw_lines:
        parts = raw.split(",", 8)
        if len(parts) != 9:
            errors.append(f"OCR line {line_number}: expected 8 coordinates and text")
            continue
        try:
            coordinates = [float(value.strip()) for value in parts[:8]]
        except ValueError:
            errors.append(f"OCR line {line_number}: invalid coordinate")
            continue
        if not all(math.isfinite(value) for value in coordinates):
            errors.append(f"OCR line {line_number}: non-finite coordinate")
            continue

        text = parts[8].strip()
        if not text:
            errors.append(f"OCR line {line_number}: empty OCR text")
            continue

        xs = coordinates[0::2]
        ys = coordinates[1::2]
        parsed_lines.append({
            "text": text,
            "region": "BODY",
            "boxes": [{"bbox": [min(xs), min(ys), max(xs), max(ys)]}],
        })

    if not parsed_lines:
        return content, [], [], False

    normalized = "\n".join(line["text"] for line in parsed_lines)
    return normalized, parsed_lines, errors, True


def parse_amount(text: str) -> Decimal:
    """'1,234.56' / '1.234,56' / '86.42' / '86,42' / '86.000' -> Decimal."""
    s = re.sub(r"[^\d.,\-+]", "", text.strip())
    if not s or not re.search(r"\d", s):
        raise ValueError(f"Invalid amount: {text!r}")

    has_dot, has_comma = "." in s, "," in s
    if has_dot and has_comma:
        # dấu xuất hiện sau cùng là dấu thập phân
        if s.rfind(".") > s.rfind(","):
            s = s.replace(",", "")
        else:
            s = s.replace(".", "").replace(",", ".")
    elif has_comma:
        parts = s.split(",")
        if len(parts) == 2 and len(parts[1]) in (1, 2):
            s = parts[0] + "." + parts[1]
        else:
            s = s.replace(",", "")
    elif has_dot:
        parts = s.split(".")
        if len(parts) > 2 or (len(parts) == 2 and len(parts[1]) == 3 and len(parts[0]) <= 3 and parts[0] != "0"):
            # '1.234.567' hoặc '86.000' -> dấu chấm ngăn cách hàng nghìn (kiểu VND)
            s = "".join(parts)
    try:
        return Decimal(s).quantize(Decimal("0.01"))
    except InvalidOperation as exc:
        raise ValueError(f"Invalid amount: {text!r}") from exc


def parse_iso_date(value: str) -> date:
    return datetime.strptime(value.strip(), "%Y-%m-%d").date()


def find_date(text: str) -> date | None:
    for pattern, order in _DATE_PATTERNS:
        for m in pattern.finditer(text):
            a, b, c = (int(g) for g in m.groups())
            y, mo, d = (a, b, c) if order == "ymd" else (c, b, a)
            try:
                return date(y, mo, d)
            except ValueError:
                # thử đảo ngày/tháng (vd. 11/18/2026 kiểu Mỹ)
                if order == "dmy":
                    try:
                        return date(c, a, b)
                    except ValueError:
                        pass
    for fmt in _TEXT_DATE_FORMATS:
        for m in re.finditer(r"[A-Za-z]{3,9}\.? \d{1,2},? \d{4}|\d{1,2} [A-Za-z]{3,9} \d{4}", text):
            try:
                return datetime.strptime(m.group(0).replace(".", "").replace(",", ",") , fmt).date()
            except ValueError:
                continue
    return None


def detect_currency(text: str) -> str | None:
    if re.search(r"\bVND\b", text, re.IGNORECASE):
        return "VND"
    for sym, code in _CURRENCY_SYMBOLS.items():
        if sym in text:
            return code
    m = re.search(r"\b(USD|EUR|GBP|JPY|SGD|AUD|CAD)\b", text, re.IGNORECASE)
    return m.group(1).upper() if m else None


# ---------- TXT ----------
def parse_txt(
    filename: str,
    content: str,
    *,
    allow_largest_amount_fallback: bool = True,
) -> tuple[list[ParsedReceipt], list[ParseIssue]]:
    lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
    if not lines:
        return [], [ParseIssue(file=filename, message="File is empty")]

    warnings: list[str] = []

    # Merchant: dòng đầu tiên không phải ngày/số tiền thuần
    merchant = next(
        (ln for ln in lines if re.search(r"[A-Za-zÀ-ỹ]", ln) and not find_date(ln)),
        lines[0],
    )

    # Date
    receipt_date = None
    for ln in lines:
        receipt_date = find_date(ln)
        if receipt_date:
            break
    if receipt_date is None:
        return [], [ParseIssue(file=filename, message="Could not find a date (use YYYY-MM-DD)")]

    # Total: dòng 'total' cuối cùng (bỏ subtotal)
    total = None
    for ln in reversed(lines):
        if _TOTAL_RE.search(ln) and not _SKIP_TOTAL_RE.search(ln):
            nums = _AMOUNT_RE.findall(ln)
            if nums:
                try:
                    total = parse_amount(nums[-1])
                    break
                except ValueError:
                    continue
    if total is None:
        if not allow_largest_amount_fallback:
            return [], [
                ParseIssue(file=filename, message="Could not find a TOTAL line")
            ]
        candidates = []
        for ln in lines:
            for n in _AMOUNT_RE.findall(ln):
                try:
                    candidates.append(parse_amount(n))
                except ValueError:
                    pass
        if not candidates:
            return [], [ParseIssue(file=filename, message="Could not find a total amount")]
        total = max(candidates)
        warnings.append("No 'total' line found — used the largest amount. Please check.")

    # Items: các dòng có chữ + số tiền, không phải dòng total/date
    items = [
        ln
        for ln in lines[1:]
        if _AMOUNT_RE.search(ln)
        and re.search(r"[A-Za-zÀ-ỹ]", ln)
        and not _TOTAL_RE.search(ln)
        and not _SKIP_TOTAL_RE.search(ln)
        and not find_date(ln)
    ][:50]

    currency = detect_currency(content) or "USD"
    if detect_currency(content) is None:
        warnings.append("Currency not detected — defaulted to USD.")

    receipt = ParsedReceipt(
        merchant=merchant[:120],
        date=receipt_date,
        total=total,
        currency=currency,
        items=items,
        source_file=filename,
        warnings=warnings,
    )
    return [receipt], []


# ---------- CSV ----------
def parse_csv(filename: str, content: str) -> tuple[list[ParsedReceipt], list[ParseIssue]]:
    receipts: list[ParsedReceipt] = []
    issues: list[ParseIssue] = []

    try:
        dialect = csv.Sniffer().sniff(content[:2048], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel

    reader = csv.DictReader(io.StringIO(content), dialect=dialect)
    if not reader.fieldnames:
        return [], [ParseIssue(file=filename, message="File is empty")]

    # chuẩn hóa tên cột
    reader.fieldnames = [(h or "").strip().lower() for h in reader.fieldnames]
    missing = REQUIRED_COLUMNS - set(reader.fieldnames)
    if missing:
        return [], [
            ParseIssue(file=filename, message=f"Missing columns: {', '.join(sorted(missing))}")
        ]

    for idx, row in enumerate(reader, start=1):
        if idx > MAX_CSV_ROWS:
            issues.append(ParseIssue(file=filename, message=f"Only the first {MAX_CSV_ROWS} rows were read"))
            break
        row = {k: (v or "").strip() for k, v in row.items() if k}
        if not any(row.values()):
            continue  # dòng trống

        merchant = row.get("merchant", "")
        if not merchant:
            issues.append(ParseIssue(file=filename, row=idx, message="Merchant is empty"))
            continue
        try:
            d = parse_iso_date(row.get("date", ""))
        except ValueError:
            issues.append(ParseIssue(file=filename, row=idx, message="Invalid date (use YYYY-MM-DD)"))
            continue
        try:
            total = parse_amount(row.get("total", ""))
        except ValueError:
            issues.append(ParseIssue(file=filename, row=idx, message="Invalid total (use numbers only)"))
            continue

        currency = (row.get("currency") or "USD").upper()
        warnings = []
        if not re.fullmatch(r"[A-Z]{3}", currency):
            warnings.append(f"Unusual currency code: {currency}")

        receipts.append(
            ParsedReceipt(
                merchant=merchant[:120],
                date=d,
                total=total,
                category=row.get("category") or None,
                currency=currency,
                notes=row.get("notes") or None,
                source_file=filename,
                source_row=idx,
                warnings=warnings,
            )
        )
    return receipts, issues