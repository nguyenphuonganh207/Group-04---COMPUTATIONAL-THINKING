"""Module 5: Field Extractor — Trích xuất Store, Date, Totals (W1-04).

Thực thi hợp đồng ``smart_receipt.header_footer.extract_header_footer(lines)``
theo thiết kế tại ``idea/IDEA.md`` (mục 3.3) và schema tại ``src/stubs.py`` / ``src/schema.py``.
"""

from __future__ import annotations

import re
from typing import Any, Sequence

try:
    from ..semantic_splitter.body_anchor import is_table_header
    from ..semantic_splitter.models import Line
except ImportError:
    from semantic_splitter.body_anchor import is_table_header
    from semantic_splitter.models import Line

# ---------------------------------------------------------------------------
# Hằng số & Biểu thức chính quy cho Store Name (Mục 3.3.A)
# ---------------------------------------------------------------------------

# Các dòng nhiễu đầu phiếu cần bỏ qua khi tìm tên cửa hàng.
STORE_NOISE_LINE_RE = re.compile(
    r"^\W*(?:(?:\*+\s*)?COPY(?:\s*\*+)?|SIMPLIFIED\s+TAX\s+INVOICE|TAX\s+INVOICE|"
    r"INVOICE|CASH\s*BILL|OFFICIAL\s+RECEIPT|RECEIPT|WELCOME(?:\s+TO)?|"
    r"DUPLICATE|ORIGINAL|POS\s+RECEIPT|BILL)\W*$",
    re.IGNORECASE,
)

# Tên người thu thập/scan hóa đơn trong bộ SROIE nằm ở dòng L00 (nếu dòng dưới là tên công ty).
SROIE_SCANNER_NAME_RE = re.compile(
    r"^(?:TAN\s+WOON\s+YANN|TAN\s+CHAY\s+YEE|WONG\s+[A-Z\s]+|\d[\d\s\-]*)$",
    re.IGNORECASE,
)

# Hậu tố pháp nhân / từ khóa nhận diện tên doanh nghiệp (Ưu tiên 1 — ~85% hóa đơn).
COMPANY_SUFFIX_RE = re.compile(
    r"\b(?:SDN\.?\s*B[HN]D\.?|BERHAD|ENTERPRISES?|TRADING|RESTAURANTS?|RESTORAN|"
    r"PHARMACY|PLT|PERNIAGAAN|KEDAI|PASARAYA|SUPERMARKET|HYPERMARKET|MINIMARKET|"
    r"MINI\s+MARKET|MART|MARKET|BAKERY|CAFE|BISTRO|COFFEE|HARDWARE|STATIONERY|"
    r"BOOKSTORE|BOOKS|GIFT|DECO|MACHINERY|MOTOR|GALLERY|DELIGHTS|HOLDINGS|"
    r"INTERNATIONAL|INDUSTRIES|CORPORATION|CO\.?\s*(?:LTD|SDN)|PETRO)\b",
    re.IGNORECASE,
)

# Dòng chỉ chứa hậu tố pháp nhân (cần ghép với dòng ngay phía trên).
PURE_COMPANY_SUFFIX_RE = re.compile(
    r"^\W*(?:SDN\.?\s*B[HN]D\.?|BERHAD|PLT|ENTERPRISE|TRADING)(?:\s*\([^)]*\))?\W*$",
    re.IGNORECASE,
)

# Các mẫu không phải tên cửa hàng (địa chỉ, điện thoại, mã đăng ký, ngày giờ, tiền).
NON_STORE_LINE_RE = re.compile(
    r"\b(?:JALAN|JLN|TAMAN|TMN|LORONG|PERSIARAN|BATU\s+\d|NO\.?\s*\d|LOT\s+\d|"
    r"TEL|FAX|PHONE|HOTLINE|EMAIL|WEBSITE|WWW\.|GST\s*(?:REG|NO|ID)|"
    r"CO\.?\s*(?:REG|NO|RFG)|BR\s*NO|COMPANY\s+NO|ROC|ROB|"
    r"CASHIER|OPERATOR|SERVER|INVOICE\s*NO|BILL\s*NO|RECEIPT\s*NO|DATE|TIME|"
    r"THANK\s+YOU|GOODS\s+SOLD|RETURNABLE|REFUNDABLE)\b"
    r"|^\s*\(?[A-Z]{0,3}\d{5,9}\s*-\s*[A-Z0-9]\)?\s*$"  # mã đăng ký công ty đứng riêng (VD: "(801580-T)")
    r"|\b\d{5}\b",  # mã bưu chính 5 số
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Biểu thức chính quy cho Ngày tháng (Mục 3.3.B)
# ---------------------------------------------------------------------------

_MONTH_MAP = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
}

# 1. Dạng số D/M/Y hoặc M/D/Y: dd/mm/yyyy, dd-mm-yy, dd.mm.yyyy
DATE_DMY_RE = re.compile(
    r"(?<![\d/.\-])(\d{1,2})\s*([/\-.])\s*(\d{1,2})\s*\2\s*(\d{2,4})(?![\d/.\-])"
)

# 2. Dạng số Y/M/D: yyyy-mm-dd, yyyy/mm/dd
DATE_YMD_RE = re.compile(
    r"(?<![\d/.\-])((?:19|20)\d{2})\s*([/\-.])\s*(\d{1,2})\s*\2\s*(\d{1,2})(?![\d/.\-])"
)

# 3a. Dạng chữ Ngày-Tháng-Năm: 12 Mar 2018, 12-JAN-19, 12 JAN, 2018
DATE_TEXT_DMY_RE = re.compile(
    r"\b(\d{1,2})\s*[-/\s]\s*(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[A-Z]*"
    r"\s*[-/,\s]\s*(\d{2,4})\b",
    re.IGNORECASE,
)

# 3b. Dạng chữ Tháng-Ngày-Năm: OCT 3, 2016
DATE_TEXT_MDY_RE = re.compile(
    r"\b(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[A-Z]*\s+(\d{1,2})"
    r"\s*[,/\-\s]\s*(\d{2,4})\b",
    re.IGNORECASE,
)

# 4. Dạng 8 chữ số viết liền YYYYMMDD hoặc DDMMYYYY (VD: 20180428, 25032018)
DATE_COMPACT_YMD_RE = re.compile(
    r"(?<!\d)((?:199\d|20[0-3]\d))(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)"
)
DATE_COMPACT_DMY_RE = re.compile(
    r"(?<!\d)(0[1-9]|[12]\d|3[01])(0[1-9]|1[0-2])((?:199\d|20[0-3]\d))(?!\d)"
)

# ---------------------------------------------------------------------------
# Biểu thức chính quy cho Tiền tệ & FOOTER (Mục 3.3.C)
# ---------------------------------------------------------------------------

# Bắt số tiền thập phân có dấu âm/dương tùy chọn (VD: "32.60", "1,234.50", "-0.02", "-RM 0.02")
SIGNED_MONEY_RE = re.compile(
    r"(?:(-)\s*(?:RM|MYR)?\s*)?(?<![\d.])(\d[\d,]*\.\d{2})(?![\d.])",
    re.IGNORECASE,
)

# Điểm cắt bảng thuế ở cuối FOOTER (Bẫy 4)
GST_SUMMARY_CUTOFF_RE = re.compile(
    r"\b(?:GST\s*SUMMARY|TAX\s*SUMMARY|GST\s*ANALYSIS|G\s*UMMARY)\b"
    r"|\bTAX\s+CODE\b.*\b(?:AMOUNT|AMT|TAX)\b"
    r"|\bCODE\s+AMOUNT\s+%\s+TAX\b",
    re.IGNORECASE,
)

# Nhãn Subtotal
SUBTOTAL_LINE_RE = re.compile(
    r"\b(?:SUB\s*-?\s*T[O0A]TAL|GROSS\s+(?:AMT|AMOUNT|TOTAL)|"
    r"TOTAL\s+SALES?\s*\(?EXCL[A-Z\s.]*\)?|"
    r"TOTAL\s+EXCL(?:UDE|UDING|\.|,)?(?:\s+OF)?\s*(?:\d+%\s*)?GST)\b",
    re.IGNORECASE,
)

# Nhãn Discount
DISCOUNT_LINE_RE = re.compile(
    r"\b(?:DISCOUNT|DISC\.?)\b(?!\s*(?:AMOUNT|PRICE|RM\s+RM))",
    re.IGNORECASE,
)

# Nhãn Tax / GST
TAX_LINE_RE = re.compile(
    r"\b(?:TOTAL\s+(?:GST|TAX)|TAX\s+TOTAL|GST\s*/\s*TAX|GST\s*@?\s*\d+%?|"
    r"GST\s*\(\d+%\)|SVR\s+TAX|SERVICE\s+TAX|"
    r"(?:GST|TAX)\s+\d+(?:\.\d+)?%|(?:\d+(?:\.\d+)?%\s+)?GST\s*\(?RM\)?)\b",
    re.IGNORECASE,
)

# Nhãn Rounding
ROUNDING_LINE_RE = re.compile(
    r"\b(?:ROUNDING|ROUR\s*DING|ROUND(?:ED)?\s+ADJ(?:USTMENT)?)\b",
    re.IGNORECASE,
)

# Nhãn Thanh toán (Cash / Change / Card) — đánh dấu đã qua vùng Total chính
PAYMENT_LINE_RE = re.compile(
    r"\b(?:CASH(?:\s+RECEIVED|\s+TENDERED)?|CHANGE(?:\s+DUE)?|TENDER(?:ED)?|"
    r"VISA|MASTER\s*CARD|CREDIT\s+CARD|DEBIT\s+CARD|PAYMENT|PAID)\b",
    re.IGNORECASE,
)

# Nhãn ứng viên Total hợp lệ
TOTAL_CANDIDATE_RE = re.compile(
    r"\b(?:GRAND\s+TOTAL|NET(?:T)?\s+(?:TOTAL|AMT|AMOUNT)|"
    r"TOTAL\s+ROUNDED|ROUND(?:ED|\s+D)?\s+TOTAL|"
    r"TOTAL\s+AMT(?:\s+ROUNDED|\s+PAYABLE)?|TOTAL\s+AMOUNT|"
    r"(?:AMOUNT|AMT)\s+DUE|TOTAL\s+PAYABLE|"
    r"TOTAL\s+SALES?(?:\s*\(?INCL[A-Z\s.,]*\)?)?|"
    r"TOTAL\s+INCL(?:UDE|UDES|UDING|\.|,)?(?:\s+OF)?\s*(?:GST|\d+%\s*GST|\d+%)|"
    r"TAKEOUT\s+TOTAL|T[O0A]TAL|TTL)\b"
    r"|^\s*(?:TO|TL)\s*:\s*(?:RM)?\b",
    re.IGNORECASE,
)

# Từ khóa cấm khi xét ứng viên Total (Blacklist mục 3.3.C.2)
TOTAL_BLACKLIST_RE = re.compile(
    r"\b(?:SUB\s*-?\s*T[O0A]TAL|TOTAL\s+EXCL(?:UDE|UDING|\.|,)?|"
    r"EXCLUDING\s+GST|EXCLUDED\s+GST|EXCL\s*[.,]?\s*\d*%\s*GST|"
    r"TOTAL\s+(?:GST|TAX)|TAX\s+TOTAL|CASH|CHANGE|TENDER(?:ED)?|"
    r"TOT(?:AL)?\s+QTY|QTY\s+TOTAL|TOTAL\s+ITEMS?|ITEM\s+COUNT|QTY\s+COUNT|"
    r"DISCOUNT|SAVINGS?|TOTAL\s+LOADING\s+CHARGES|TOTAL\s+POINTS)\b",
    re.IGNORECASE,
)

# Dòng chỉ chứa đơn vị tiền và con số (VD: "RM 60.30" hoặc "32.70")
BARE_MONEY_LINE_RE = re.compile(
    r"^\s*(?:RM|MYR)?\s*(\d[\d,]*\.\d{2})\s*$",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Các hàm tiện ích chuyển đổi tiền tệ
# ---------------------------------------------------------------------------


def parse_signed_money_list(text: str) -> list[int]:
    """Trích xuất tất cả số tiền trên dòng theo đơn vị nhỏ nhất (int cents/sen), giữ dấu âm."""
    results: list[int] = []
    for sign, raw_num in SIGNED_MONEY_RE.findall(text):
        cleaned = raw_num.replace(",", "")
        cents = int(round(float(cleaned) * 100))
        if sign == "-":
            cents = -cents
        results.append(cents)
    return results


def _last_money_cents(text: str, signed: bool = False) -> int | None:
    vals = parse_signed_money_list(text)
    if not vals:
        return None
    val = vals[-1]
    return val if signed else abs(val)


# ---------------------------------------------------------------------------
# 1. Trích xuất Store Name (Mục 3.3.A)
# ---------------------------------------------------------------------------


def _clean_store_text(text: str) -> str:
    cleaned = re.sub(r"^\s*WELCOME\s+TO\s+", "", text, flags=re.IGNORECASE).strip()
    return cleaned.strip(" *-_:")


def _alpha_ratio(text: str) -> float:
    non_space = [ch for ch in text if not ch.isspace()]
    if not non_space:
        return 0.0
    alpha = sum(1 for ch in non_space if ch.isalpha())
    return alpha / len(non_space)


def extract_store(header_texts: Sequence[str], fallback_texts: Sequence[str] = ()) -> str | None:
    """Trích xuất tên cửa hàng từ các dòng ``HEADER``."""
    candidates: list[str] = []
    for raw in header_texts:
        t = _clean_store_text(raw)
        if not t or STORE_NOISE_LINE_RE.match(t) or is_table_header(t):
            continue
        candidates.append(t)

    if not candidates and fallback_texts:
        for raw in fallback_texts:
            t = _clean_store_text(raw)
            if t and COMPANY_SUFFIX_RE.search(t) and not NON_STORE_LINE_RE.search(t):
                return t
        return None

    if not candidates:
        return None

    top_candidates = candidates[:6]

    # Ưu tiên 1: Nhận diện hậu tố pháp nhân / từ khóa doanh nghiệp (COMPANY_SUFFIX_RE)
    for idx, line in enumerate(top_candidates):
        if NON_STORE_LINE_RE.search(line) and not COMPANY_SUFFIX_RE.search(line):
            continue
        if COMPANY_SUFFIX_RE.search(line):
            if idx > 0 and PURE_COMPANY_SUFFIX_RE.match(line):
                prev = top_candidates[idx - 1]
                if not SROIE_SCANNER_NAME_RE.match(prev) and not NON_STORE_LINE_RE.search(prev):
                    return f"{prev} {line}"
            if idx > 0 and not SROIE_SCANNER_NAME_RE.match(top_candidates[idx - 1]):
                prev = top_candidates[idx - 1]
                if prev.endswith("&") or (
                    COMPANY_SUFFIX_RE.search(prev)
                    and not NON_STORE_LINE_RE.search(prev)
                ):
                    return f"{prev} {line}"
            if idx + 1 < len(top_candidates) and PURE_COMPANY_SUFFIX_RE.match(top_candidates[idx + 1]):
                return f"{line} {top_candidates[idx + 1]}"
            if line.endswith("&") and idx + 1 < len(top_candidates):
                nxt = top_candidates[idx + 1]
                if not NON_STORE_LINE_RE.search(nxt):
                    return f"{line} {nxt}"
            return line

    # Ưu tiên 2: Chọn dòng đầu tiên có tỷ lệ chữ cái >= 60%, không phải metadata/địa chỉ/SROIE scanner name
    for idx, line in enumerate(top_candidates):
        if idx == 0 and len(top_candidates) > 1 and SROIE_SCANNER_NAME_RE.match(line):
            continue
        if NON_STORE_LINE_RE.search(line):
            continue
        if DATE_DMY_RE.search(line) or DATE_YMD_RE.search(line) or SIGNED_MONEY_RE.search(line):
            continue
        alpha_count = sum(1 for ch in line if ch.isalpha())
        if alpha_count >= 3 and _alpha_ratio(line) >= 0.60:
            if idx + 1 < len(top_candidates) and PURE_COMPANY_SUFFIX_RE.match(top_candidates[idx + 1]):
                return f"{line} {top_candidates[idx + 1]}"
            if line.endswith("&") and idx + 1 < len(top_candidates):
                nxt = top_candidates[idx + 1]
                if not NON_STORE_LINE_RE.search(nxt):
                    return f"{line} {nxt}"
            return line

    return top_candidates[0]


# ---------------------------------------------------------------------------
# 2. Trích xuất Date & cờ date_ambiguous (Mục 3.3.B)
# ---------------------------------------------------------------------------


def _is_valid_day_month_year(a: int, b: int, year: int) -> bool:
    if year < 100:
        if not (0 <= year <= 99):
            return False
    elif not (1990 <= year <= 2039):
        return False
    dmy_ok = 1 <= a <= 31 and 1 <= b <= 12
    mdy_ok = 1 <= a <= 12 and 1 <= b <= 31
    return dmy_ok or mdy_ok


def extract_date(texts: Sequence[str]) -> tuple[str | None, bool]:
    """Quét tìm ngày hóa đơn và kiểm tra tính mơ hồ ``date_ambiguous``."""
    for text in texts:
        # 1. Định dạng D/M/Y hoặc M/D/Y
        for m in DATE_DMY_RE.finditer(text):
            a_str, sep, b_str, y_str = m.group(1), m.group(2), m.group(3), m.group(4)
            a, b, y = int(a_str), int(b_str), int(y_str)
            if _is_valid_day_month_year(a, b, y):
                raw_date = f"{a_str}{sep}{b_str}{sep}{y_str}"
                ambiguous = (1 <= a <= 12) and (1 <= b <= 12) and (a != b)
                return raw_date, ambiguous

        # 2. Định dạng YYYY-MM-DD
        for m in DATE_YMD_RE.finditer(text):
            y_str, sep, mo_str, d_str = m.group(1), m.group(2), m.group(3), m.group(4)
            y, mo, d = int(y_str), int(mo_str), int(d_str)
            if 1990 <= y <= 2039 and 1 <= mo <= 12 and 1 <= d <= 31:
                raw_date = f"{y_str}{sep}{mo_str}{sep}{d_str}"
                return raw_date, False

        # 3a. Định dạng chữ DD MMM YYYY (VD: 12 Mar 2018)
        for m in DATE_TEXT_DMY_RE.finditer(text):
            d_str, mon_str, y_str = m.group(1), m.group(2).upper()[:3], m.group(3)
            d, y = int(d_str), int(y_str)
            if mon_str in _MONTH_MAP and 1 <= d <= 31 and (y < 100 or 1990 <= y <= 2039):
                return m.group(0).strip(), False

        # 3b. Định dạng chữ MMM DD, YYYY (VD: OCT 3, 2016)
        for m in DATE_TEXT_MDY_RE.finditer(text):
            mon_str, d_str, y_str = m.group(1).upper()[:3], m.group(2), m.group(3)
            d, y = int(d_str), int(y_str)
            if mon_str in _MONTH_MAP and 1 <= d <= 31 and (y < 100 or 1990 <= y <= 2039):
                return m.group(0).strip(), False

        # 4. Định dạng 8 chữ số YYYYMMDD hoặc DDMMYYYY
        for m in DATE_COMPACT_YMD_RE.finditer(text):
            return m.group(0), False
        for m in DATE_COMPACT_DMY_RE.finditer(text):
            d, mo = int(m.group(1)), int(m.group(2))
            ambiguous = (1 <= d <= 12) and (1 <= mo <= 12) and (d != mo)
            return m.group(0), ambiguous

    return None, False


# ---------------------------------------------------------------------------
# 3. Trích xuất Totals từ FOOTER (Mục 3.3.C)
# ---------------------------------------------------------------------------


def extract_totals(footer_texts: Sequence[str]) -> dict[str, Any]:
    """Quét các dòng ``FOOTER`` (trước ``GST SUMMARY``) để trích xuất bộ trường ``totals``."""
    subtotal: int | None = None
    all_subtotals: list[int] = []
    tax: int = 0
    discount: int = 0
    rounding: int = 0
    cash_amount: int | None = None
    change_amount: int = 0
    total_candidates_bottom_up: list[int] = []

    # Bước 1: Cắt bỏ phần từ bảng GST SUMMARY / TAX SUMMARY trở xuống (Bẫy 4)
    active_lines: list[str] = []
    for text in footer_texts:
        if GST_SUMMARY_CUTOFF_RE.search(text):
            break
        active_lines.append(text)

    seen_payment = False
    n = len(active_lines)
    i = 0
    while i < n:
        line = active_lines[i]
        money_val = _last_money_cents(line, signed=False)
        signed_val = _last_money_cents(line, signed=True)
        consumed_next = False

        # Hỗ trợ trường hợp nhãn nằm trên dòng i, còn số tiền nằm ở dòng i + 1 (hoặc i - 1 nếu dòng i - 1 là số tiền trần)
        if money_val is None:
            if i + 1 < n and BARE_MONEY_LINE_RE.match(active_lines[i + 1]):
                money_val = _last_money_cents(active_lines[i + 1], signed=False)
                signed_val = _last_money_cents(active_lines[i + 1], signed=True)
                consumed_next = True
            elif i > 0 and BARE_MONEY_LINE_RE.match(active_lines[i - 1]):
                money_val = _last_money_cents(active_lines[i - 1], signed=False)
                signed_val = _last_money_cents(active_lines[i - 1], signed=True)
            elif (
                TOTAL_CANDIDATE_RE.search(line)
                and not TOTAL_BLACKLIST_RE.search(line)
                and i + 1 < n
            ):
                # Trường hợp nhãn TOTAL INCL GST lệch dòng với số tiền (số tiền bị ghép vào dòng kế tiếp)
                money_val = _last_money_cents(active_lines[i + 1], signed=False)

        # Kiểm tra dòng thanh toán (CASH / CHANGE / VISA)
        if PAYMENT_LINE_RE.search(line):
            if not TOTAL_CANDIDATE_RE.search(line):
                seen_payment = True
            if re.search(r"\bCHANGE\b", line, re.IGNORECASE) and money_val is not None:
                change_amount = money_val
            elif money_val is not None and cash_amount is None:
                cash_amount = money_val

        # 1. Subtotal
        if SUBTOTAL_LINE_RE.search(line) and money_val is not None:
            if subtotal is None:
                subtotal = money_val
            all_subtotals.append(money_val)

        # 2. Discount
        elif DISCOUNT_LINE_RE.search(line) and money_val is not None:
            discount = money_val

        # 3. Rounding
        elif ROUNDING_LINE_RE.search(line) and not TOTAL_CANDIDATE_RE.search(line):
            if signed_val is not None:
                rounding = signed_val
            next_idx = i + (2 if consumed_next else 1)
            if next_idx < n and BARE_MONEY_LINE_RE.match(active_lines[next_idx]):
                bare_total = _last_money_cents(active_lines[next_idx], signed=False)
                if bare_total is not None and bare_total > 0:
                    total_candidates_bottom_up.append(bare_total)

        # 4. Tax / GST (trước GST SUMMARY)
        elif TAX_LINE_RE.search(line) and money_val is not None:
            tax = money_val
            next_idx = i + (2 if consumed_next else 1)
            if next_idx < n and BARE_MONEY_LINE_RE.match(active_lines[next_idx]):
                bare_total = _last_money_cents(active_lines[next_idx], signed=False)
                if bare_total is not None and bare_total > 0:
                    total_candidates_bottom_up.append(bare_total)

        # 5. Ứng viên Total chính
        if (
            TOTAL_CANDIDATE_RE.search(line)
            and not TOTAL_BLACKLIST_RE.search(line)
            and money_val is not None
        ):
            is_post_payment_gst_note = (
                seen_payment
                and re.search(r"TOTAL\s+INCLUDES?\s+\d+%\s+GST", line, re.IGNORECASE) is not None
            )
            if not is_post_payment_gst_note and (money_val > 0 or not total_candidates_bottom_up):
                total_candidates_bottom_up.append(money_val)

        i += 2 if consumed_next else 1

    # Fallback: nếu hóa đơn chỉ in SUBTOTAL (VD: Watsons) hoặc chỉ in CASH
    if not total_candidates_bottom_up:
        if all_subtotals:
            total_candidates_bottom_up.extend(all_subtotals)
        elif cash_amount is not None and cash_amount >= change_amount:
            total_candidates_bottom_up.append(cash_amount - change_amount)

    # Sắp xếp ứng viên từ dòng thấp nhất trong FOOTER trở lên trên (loại trùng lặp, giữ thứ tự)
    ordered_candidates: list[int] = []
    for cand in reversed(total_candidates_bottom_up):
        if cand not in ordered_candidates:
            ordered_candidates.append(cand)

    non_zero = [c for c in ordered_candidates if c > 0]
    if non_zero:
        ordered_candidates = non_zero + [c for c in ordered_candidates if c == 0]

    extracted_total = ordered_candidates[0] if ordered_candidates else None

    return {
        "subtotal": subtotal,
        "tax": tax,
        "discount": discount,
        "rounding": rounding,
        "extracted_total": extracted_total,
        "total_candidates": ordered_candidates,
    }


# ---------------------------------------------------------------------------
# Hàm hợp đồng chính: extract_header_footer(lines)
# ---------------------------------------------------------------------------


def extract_header_footer(lines: Sequence[dict[str, Any] | Line]) -> dict[str, Any]:
    """Hợp đồng stage ``header_footer`` (W1-04): trích xuất Store, Date, Totals từ ``lines``.

    Parameters
    ----------
    lines:
        Danh sách ``SemanticLine`` từ ``build_lines(boxes)``, mỗi phần tử có dạng
        ``{"line_index": int, "region": "HEADER"|"BODY"|"FOOTER", "text": str, "boxes": list}``.

    Returns
    -------
    dict[str, Any]:
        Bản ghi thông tin Header & Footer theo đúng hợp đồng ``stubs.py`` / ``pipeline.py``.
    """
    header_texts: list[str] = []
    footer_texts: list[str] = []
    all_texts: list[str] = []

    for item in lines:
        if isinstance(item, Line):
            text = item.text.strip()
            region = "HEADER"
        else:
            text = str(item.get("text", "")).strip()
            region = str(item.get("region", "")).upper()
        if not text:
            continue
        all_texts.append(text)
        if region == "HEADER":
            header_texts.append(text)
        elif region == "FOOTER":
            footer_texts.append(text)

    store = extract_store(header_texts, fallback_texts=all_texts)

    date, date_ambiguous = extract_date(header_texts)
    if date is None:
        date, date_ambiguous = extract_date(all_texts)

    totals = extract_totals(footer_texts)

    return {
        "store": store,
        "date": date,
        "date_ambiguous": date_ambiguous,
        "subtotal": totals["subtotal"],
        "tax": totals["tax"],
        "discount": totals["discount"],
        "rounding": totals["rounding"],
        "extracted_total": totals["extracted_total"],
        "total_candidates": totals["total_candidates"],
    }
