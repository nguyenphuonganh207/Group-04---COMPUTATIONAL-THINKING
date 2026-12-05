import re
from dataclasses import dataclass
from enum import StrEnum

from .models import Line

# ---------------------------------------------------------------------------
# Regex & từ khóa
# ---------------------------------------------------------------------------

# Bẫy 2: dòng hàng kết thúc bằng giá tiền, có thể kèm mã thuế và/hoặc dấu sao
# (VD: "8.00 SR*", "193.00 SR", "9.00 *", "60.00 S6", "RM 50.00 C" ở hóa đơn xăng dầu,
# "5.00 RM" ở vé gửi xe).
TAX_CODES = ("SR", "ZRL", "ZR", "ES", "OS", "RS", "GS", "DS", "TX", "A", "C", "E", "K", "S", "Z", "R")
GROUPED_INTEGER_AMOUNT_RE = r"\d{1,3}(?:\s*,\s*\d{3})+"
SPLIT_CENTS_AMOUNT_RE = r"\d{1,5}\s+\d{2}"
SPLIT_CENTS_END_RE = re.compile(r"(?<!\d)" + SPLIT_CENTS_AMOUNT_RE + r"\s*$")
PRICE_END_RE = re.compile(
    r"(?:\d+\.\d{2}|\d{1,3}\s*,\s*\d{2}|" + GROUPED_INTEGER_AMOUNT_RE + r")"
    r"(?:\s*(?:RM|MYR|DH|\$))?"  # hậu tố tiền tệ (VD: "5.00 RM", "5.00 $")
    r"(?:\s*(?:" + "|".join(TAX_CODES) + r")\d?)?(?:\s*\*+)?\s*$",
    re.IGNORECASE,
)

# Số tiền có phần thập phân hoặc nhóm hàng nghìn (VD "1,234.50", "570 , 000").
MONEY_RE = re.compile(
    r"(?<![\d.])(?:\d[\d,]*\.\d{2}|\d{1,3}\s*,\s*\d{2}|"
    + GROUPED_INTEGER_AMOUNT_RE
    + r"|"
    + SPLIT_CENTS_AMOUNT_RE
    + r")(?![\d.])"
)

BARE_INTEGER_ITEM_PRICE_RE = re.compile(r"\bI\b.*\b\d{4,9}\s*$", re.IGNORECASE)

# Từ khóa cột của Table Header. "Mạnh" = gần như chỉ xuất hiện ở tiêu đề bảng;
# "Yếu" = cũng hay xuất hiện ở dòng tổng tiền (TOTAL RM, TOTAL AMOUNT...).
STRONG_COLUMN_KEYWORDS = (
    "QTY",
    "QUANTITY",
    "ITEM",
    "ITEMS",
    "DESCRIPTION",
    "DESC",
    "PRICE",
    "UNIT",
    "CODE",
    "PRODUCT",
    "DISC",
    "RSP",
    "UOM",
    "QTE",  # hóa đơn tiếng Pháp: "DESIGNATION P.U. QTE TOTAL"
    "DESIGNATION",
)
WEAK_COLUMN_KEYWORDS = ("AMOUNT", "AMT", "RM", "TOTAL", "TAX", "GST", "NAME")

_WORD_RE = re.compile(r"[A-Z]+")
_NUMBER_RE = re.compile(r"\d+(?![\d%])")  # số không phải phần trăm

# Dòng chứa các từ này không bao giờ là Table Header của khối mặt hàng
# (tránh bắt nhầm bảng GST SUMMARY: "GST SUMMARY AMOUNT(RM) TAX(RM)", "TAX CODE % AMOUNT GST").
# Lưu ý: không chặn "TAX"/"GST" đơn lẻ vì cột mã thuế rất phổ biến
# (VD: "DESCRIPTION QTY U.PRICE TOTAL TAX"). Ngoài ra Table Header chỉ được tìm *trước*
# dòng tổng tiền đầu tiên nên bảng thuế ở đáy phiếu đã bị loại phần lớn.
TABLE_HEADER_BLACKLIST_RE = re.compile(
    r"\b(?:SUMMARY|ANALYSIS|INCLUSIVE|TOTAL\s+QTY|TOT\s+QTY)\b|TAX\s+CODE\s*%", re.IGNORECASE
)

# Metadata đầu phiếu: không được nuốt vào BODY khi look-behind (Mỏ neo 2).
METADATA_RE = re.compile(
    r"\b(?:DATE|TIME|CASHIER|INVOICE|INV|BILL|RECEIPT|RECEIPT#|POS|TEL|FAX|PHONE|"
    r"EMAIL|E-MAIL|WEBSITE|WWW|GST|ROC|REG|CO\.?\s*NO|COMPANY|SDN|BHD|BERHAD|"
    r"ENTERPRISE|TRADING|RESTAURANT|RESTORAN|KEDAI|PERNIAGAAN|PHARMACY|PLT|JALAN|JLN|TAMAN|LOT|SELANGOR|JOHOR|KUALA|LUMPUR|"
    r"COUNTER|TABLE|SERVER|SALESPERSON|OPERATOR|MEMBER|DOC|DOCUMENT|TERMINAL|"
    r"SLIP|ORDER|TRANS|CUSTOMER|TAX|HOURS?|HRS|POINTS?)\b"
    r"|TAXINV|INV(?:OICE)?\s*NO"
    r"|\d{1,4}[/\-.]\d{1,2}[/\-.]\d{2,4}"  # ngày tháng
    r"|\d{1,2}:\d{2}",  # giờ
    re.IGNORECASE,
)

# Mã bưu chính 5 chữ số: chỉ dùng khi look-behind (không dùng khi tìm dòng giá đầu tiên,
# vì mã sản phẩm 5 chữ số như "21434 WS BABY WIPES 7.90 S" rất phổ biến).
POSTCODE_RE = re.compile(r"\b\d{5}\b")

# Bước 2: từ khóa tổng kết tài chính (đánh dấu bắt đầu FOOTER).
FOOTER_KEYWORD_RE = re.compile(
    r"SUB\s*-?\s*T[O0A]TA[L1I\]](?=\W|$)|\bT[O0A]TA[L1I\]](?=\W|$)|"
    r"NET\s+TOTAL|GRAND\s+TOTAL|"
    r"AMOUNT\s+DUE|TOTAL\s+SALES|ROUNDING|ROUND(?:ED)?\s+ADJ|"
    r"\b(?:NET|GROSS)\s+(?:AMT|AMOUNT)\b",
    re.IGNORECASE,
)

# Bước 2: loại trừ cụm đếm số lượng món hàng.
ITEM_COUNT_RE = re.compile(
    r"\b(?:TOTAL|TOT)\s*\.?\s*(?:QTY|QUANTITY|ITEMS?|PCS|UNITS?)\b|\bQTY\s+TOTAL\b",
    re.IGNORECASE,
)

# Từ khóa dự phòng khi không tìm thấy từ khóa tổng tiền (VD: hóa đơn chỉ in CASH/CHANGE).
FOOTER_FALLBACK_RE = re.compile(
    r"\b(?:CASH|CHANGE|TENDER(?:ED)?|VISA|MASTER|PAYMENT|GST\s+SUMMARY|TAX\s+SUMMARY)\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Kết quả Pha 1
# ---------------------------------------------------------------------------


class Region(StrEnum):
    """Vùng vị trí vật lý sau Pha 1 (chưa phải zone ngữ nghĩa cuối cùng)."""

    TOP = "TOP"
    BODY = "BODY"
    BOTTOM = "BOTTOM"


class BodyStartMethod(StrEnum):
    TABLE_HEADER = "TABLE_HEADER"  # Mỏ neo 1
    FIRST_PRICE_LINE = "FIRST_PRICE_LINE"  # Mỏ neo 2
    NOT_FOUND = "NOT_FOUND"


class FooterStartMethod(StrEnum):
    TOTAL_KEYWORD = "TOTAL_KEYWORD"
    PAYMENT_KEYWORD = "PAYMENT_KEYWORD"  # dự phòng: CASH/CHANGE/GST SUMMARY...
    END_OF_RECEIPT = "END_OF_RECEIPT"


@dataclass(frozen=True, slots=True)
class BodyBoundary:
    """Ranh giới khối BODY: các dòng ``[body_start_idx, footer_start_idx)``."""

    body_start_idx: int
    footer_start_idx: int
    body_start_method: BodyStartMethod
    footer_start_method: FooterStartMethod
    table_header_idx: int | None = None  # dòng tiêu đề bảng cuối cùng (nếu có)
    first_price_idx: int | None = None  # dòng giá đầu tiên (nếu dùng Mỏ neo 2)

    @property
    def body_range(self) -> range:
        return range(self.body_start_idx, self.footer_start_idx)

    @property
    def has_body(self) -> bool:
        return self.footer_start_idx > self.body_start_idx

    def region_of(self, idx: int) -> Region:
        if idx < self.body_start_idx:
            return Region.TOP
        if idx < self.footer_start_idx:
            return Region.BODY
        return Region.BOTTOM


# ---------------------------------------------------------------------------
# Các hàm nhận diện dòng
# ---------------------------------------------------------------------------


def _words(text: str) -> list[str]:
    """Tách từ chữ cái in hoa: "CODE/DESC" -> CODE, DESC; "AMOUNT(RM)" -> AMOUNT, RM."""
    return _WORD_RE.findall(text.upper())


def has_money(text: str) -> bool:
    return MONEY_RE.search(text) is not None


def ends_with_price(text: str) -> bool:
    if PRICE_END_RE.search(text):
        return True
    if (
        SPLIT_CENTS_END_RE.search(text)
        and not is_metadata(text)
        and not FOOTER_KEYWORD_RE.search(text)
        and not _NON_ITEM_RE.search(text)
        and re.search(r"[A-Z]{3,}", text, re.IGNORECASE)
    ):
        return True
    if (
        BARE_INTEGER_ITEM_PRICE_RE.search(text)
        and not is_metadata(text)
        and not FOOTER_KEYWORD_RE.search(text)
        and not ITEM_COUNT_RE.search(text)
    ):
        item_text = BARE_INTEGER_ITEM_PRICE_RE.split(text, maxsplit=1)[0]
        return re.search(r"[A-Z]{3,}", item_text, re.IGNORECASE) is not None
    return False


def count_column_keywords(text: str) -> tuple[int, int]:
    """Trả về (số từ khóa cột mạnh, số từ khóa cột yếu) khác nhau có trên dòng."""
    words = set(_words(text))
    strong = sum(1 for keyword in STRONG_COLUMN_KEYWORDS if keyword in words)
    weak = sum(1 for keyword in WEAK_COLUMN_KEYWORDS if keyword in words)
    return strong, weak


def is_table_header(text: str) -> bool:
    """Dòng tiêu đề bảng: >= 2 từ khóa cột, hoặc chỉ có DESCRIPTION; không có chữ số.

    Không cho phép chữ số (trừ phần trăm như "0%") để loại các dòng đếm như
    "ITEM (S) : 5 QTY(S) : 5". Chấp nhận riêng DESCRIPTION vì một số hóa đơn chỉ
    in tiêu đề cột mô tả. OCR của DESCRIPTION có thể sai nhẹ nếu cùng dòng có PRICE.
    """
    if _NUMBER_RE.search(text) or TABLE_HEADER_BLACKLIST_RE.search(text):
        return False
    strong, weak = count_column_keywords(text)
    words = set(_words(text))
    has_ocr_description = "PRICE" in words and any(word.startswith("DESC") for word in words)
    return strong >= 1 and (strong + weak >= 2 or "DESCRIPTION" in words or has_ocr_description)


def _is_header_continuation(text: str) -> bool:
    """Dòng phụ của tiêu đề bảng (VD: "QTY RM RM", "(RM) (RM)") — chỉ gồm từ khóa cột."""
    if has_money(text) or TABLE_HEADER_BLACKLIST_RE.search(text):
        return False
    words = _words(text)
    if not words:
        return False
    keywords = set(STRONG_COLUMN_KEYWORDS) | set(WEAK_COLUMN_KEYWORDS)
    return all(word in keywords for word in words)


def is_metadata(text: str, include_postcode: bool = False) -> bool:
    if METADATA_RE.search(text):
        return True
    return include_postcode and POSTCODE_RE.search(text) is not None


def is_footer_start(lines: list[Line], idx: int) -> bool:
    """Dòng tổng kết tài chính: có từ khóa tổng tiền + số tiền (cùng dòng hoặc dòng kế)."""
    text = lines[idx].text
    if not FOOTER_KEYWORD_RE.search(text):
        return False
    if ITEM_COUNT_RE.search(text) and not _has_total_outside_item_count(text):
        return False
    strong, _ = count_column_keywords(text)
    if strong >= 1 and not has_money(text):
        # Dòng tiêu đề cột kiểu "QTY ITEM TOTAL" (Bẫy 1).
        return False
    if has_money(text):
        return True
    if _is_pure_total_label(text) and re.search(r"\d{3,9}\s*$", text):
        return True
    # Số tiền nằm ở dòng kế tiếp ngay sát dưới (VD: "TOTAL AMOUNT" / "CASH RM 6.00").
    # Chỉ chấp nhận khi dòng hiện tại *chỉ* gồm từ khóa tổng tiền, để không bắt nhầm
    # tiêu đề cột kiểu "DESIGNATION P.U. QTE TOTAL" (Bẫy 1).
    next_idx = idx + 1
    return (
        _is_pure_total_label(text)
        and next_idx < len(lines)
        and has_money(lines[next_idx].text)
    )


_TOTAL_LABEL_WORDS = frozenset(
    {"SUB", "SUBTOTAL", "TOTAL", "NET", "GRAND", "AMOUNT", "AMT", "DUE", "RM",
     "MYR", "SALES", "ROUNDING", "ROUNDED", "ROUND", "ADJ", "ADJUSTMENT", "GROSS", "INCL",
     "INC", "GST", "PAYABLE", "OF"}
)


def _is_pure_total_label(text: str) -> bool:
    words = _words(text)
    return bool(words) and all(word in _TOTAL_LABEL_WORDS for word in words)


def _has_total_outside_item_count(text: str) -> bool:
    """VD: "TOT QTY: 1 SUB TOTAL 7.55" vẫn là dòng tổng tiền."""
    stripped = ITEM_COUNT_RE.sub(" ", text)
    return FOOTER_KEYWORD_RE.search(stripped) is not None


# ---------------------------------------------------------------------------
# Bước 1 & Bước 2
# ---------------------------------------------------------------------------


def find_table_header(lines: list[Line], stop_idx: int | None = None) -> int | None:
    """Mỏ neo 1: trả về chỉ số dòng tiêu đề bảng *cuối cùng* của cụm tiêu đề.

    Tiêu đề bảng có thể trải trên 2 dòng (VD: "CODE/DESC PRICE DISC AMOUNT" + "QTY RM RM"
    hoặc "(RM) (RM)" + "ITEM QTY RSP AMOUNT"), nên sau khi gặp dòng đầu tiên ta nuốt luôn
    các dòng tiêu đề/dòng phụ ngay sát dưới.
    """
    stop = len(lines) if stop_idx is None else min(stop_idx, len(lines))
    for idx in range(stop):
        if not is_table_header(lines[idx].text):
            continue
        last = idx
        while last + 1 < len(lines) and (
            is_table_header(lines[last + 1].text) or _is_header_continuation(lines[last + 1].text)
        ):
            last += 1
        return last
    return None


def _first_footer_keyword_idx(lines: list[Line]) -> int | None:
    for idx in range(len(lines)):
        if is_footer_start(lines, idx):
            return idx
    return None


def find_first_price_line(lines: list[Line], start: int = 0) -> int | None:
    for idx in range(start, len(lines)):
        text = lines[idx].text
        if ends_with_price(text) and not is_metadata(text):
            return idx
    return None


def find_body_start(
    lines: list[Line], max_lookbehind: int = 2
) -> tuple[int, BodyStartMethod, int | None, int | None]:
    """Bước 1. Trả về (body_start_idx, method, table_header_idx, first_price_idx)."""
    # Tiêu đề bảng phải nằm trước dòng tổng tiền đầu tiên (tránh bắt bảng ở đáy phiếu).
    first_total = _first_footer_keyword_idx(lines)
    header_idx = find_table_header(lines, stop_idx=first_total)
    if header_idx is not None:
        return header_idx + 1, BodyStartMethod.TABLE_HEADER, header_idx, None

    price_idx = find_first_price_line(lines)
    if price_idx is None:
        return len(lines), BodyStartMethod.NOT_FOUND, None, None
    if price_idx == 0:
        # Phòng thủ ảnh scan dính số tiền thừa từ mép tờ hóa đơn trước ngay dòng L001:
        # nếu phía dưới vẫn còn khối metadata/tiêu đề đầu phiếu và dòng giá thật trước
        # first_total thì bỏ qua dòng giá rác ở L001.
        stop = first_total if first_total is not None else len(lines)
        last_header_meta: int | None = None
        for idx in range(1, stop):
            text = lines[idx].text
            if is_metadata(text) or _is_title_line(text):
                last_header_meta = idx
        if last_header_meta is not None:
            later_price = find_first_price_line(lines, start=last_header_meta + 1)
            if later_price is not None and later_price < stop:
                price_idx = later_price
    if is_footer_start(lines, price_idx):
        # Dòng giá đầu tiên đã là dòng tổng tiền -> BODY rỗng.
        return price_idx, BodyStartMethod.FIRST_PRICE_LINE, None, price_idx

    # Look-behind (Bẫy 3): lùi lên các dòng tên món hàng không phải metadata.
    start = price_idx
    for _ in range(max_lookbehind):
        prev = start - 1
        if prev < 1:  # không bao giờ nuốt dòng đầu tiên (thường là tên cửa hàng)
            break
        prev_text = lines[prev].text
        if (
            not prev_text.strip()
            or is_metadata(prev_text, include_postcode=True)
            or ends_with_price(prev_text)
            or _is_header_continuation(prev_text)
            or _is_title_line(prev_text)
        ):
            break
        start = prev
    return start, BodyStartMethod.FIRST_PRICE_LINE, None, price_idx


_TITLE_RE = re.compile(
    r"^\W*(?:SIMPLIFIED\s+)?(?:TAX\s+)?(?:INVOICE|RECEIPT|CASH\s*BILL|CASH|BILL|COPY|"
    r"OFFICIAL\s+RECEIPT|SALES?\s+RECEIPT)\W*$",
    re.IGNORECASE,
)


def _is_title_line(text: str) -> bool:
    return _TITLE_RE.match(text) is not None


_NON_ITEM_RE = re.compile(
    r"\b(?:DISC\w*|ROUND\w*|RND|ADJ\w*|CASH|CHANGE|GST|TAX|SERVICE|SVC|SRV|CHARGE|CHG|"
    r"PAYMENT|PAID|TENDER\w*|VISA|MASTER\w*|CARD|DEBIT|CREDIT|EDC|AMOUNT|AMT|DUE|"
    r"BALANCE|NETT?|VOUCHER|POINTS?|DEPOSIT|PAYABLE|QTY|ITEMS?|TOTAL|TTL|SAVINGS?)\b",
    re.IGNORECASE,
)


def _is_item_like(text: str) -> bool:
    """Dòng món hàng "chắc chắn": kết thúc bằng giá, có tên chữ, không chứa từ khóa thanh toán."""
    return (
        ends_with_price(text)
        and not _NON_ITEM_RE.search(text)
        and not is_metadata(text)
        and re.search(r"[A-Z]{3,}", text.upper()) is not None
    )


def _label_signature(text: str) -> tuple[str, ...]:
    """2 từ chữ cái đầu tiên của nhãn, bỏ qua số: "TOTAL 0% SUPPLIES: 7.61" -> (TOTAL, SUPPLIES)."""
    return tuple(_words(text)[:2])


def _is_section_subtotal(lines: list[Line], idx: int) -> bool:
    """Dòng tổng phụ của một nhóm hàng, VD hóa đơn Gardenia::

        TOTAL 0% SUPPLIES: 7.61                 <- tổng phụ nhóm 1 (không phải FOOTER)
        CR-CHOCLT 0.72 20 0 0 20 14.40          <- nhóm hàng 2
        TOTAL 6% SUPPLIES (EXCL. GST): 24.00    <- FOOTER thật bắt đầu ở đây

    Điều kiện: ngay dưới là các dòng món hàng chắc chắn, và dòng tổng tiền kế tiếp sau
    khối hàng đó có *cùng nhãn* (2 từ đầu) với dòng hiện tại.
    """
    next_idx = idx + 1
    if next_idx >= len(lines) or not _is_item_like(lines[next_idx].text):
        return False
    later = next_idx
    while later < len(lines) and _is_item_like(lines[later].text):
        later += 1
    if later >= len(lines) or not is_footer_start(lines, later):
        return False
    signature = _label_signature(lines[idx].text)
    return len(signature) == 2 and signature == _label_signature(lines[later].text)


def find_footer_start(lines: list[Line], body_start_idx: int) -> tuple[int, FooterStartMethod]:
    """Bước 2. Chỉ quét từ ``body_start_idx`` trở xuống."""
    for idx in range(body_start_idx, len(lines)):
        if is_footer_start(lines, idx) and not _is_section_subtotal(lines, idx):
            return idx, FooterStartMethod.TOTAL_KEYWORD
    for idx in range(body_start_idx, len(lines)):
        if FOOTER_FALLBACK_RE.search(lines[idx].text):
            return idx, FooterStartMethod.PAYMENT_KEYWORD
    return len(lines), FooterStartMethod.END_OF_RECEIPT


def detect_body_boundary(lines: list[Line], max_lookbehind: int = 2) -> BodyBoundary:
    """Pha 1: xác định ``[body_start_idx, footer_start_idx)`` cho danh sách dòng đã sort."""
    body_start, body_method, header_idx, price_idx = find_body_start(lines, max_lookbehind)
    footer_start, footer_method = find_footer_start(lines, body_start)
    return BodyBoundary(
        body_start_idx=body_start,
        footer_start_idx=footer_start,
        body_start_method=body_method,
        footer_start_method=footer_method,
        table_header_idx=header_idx,
        first_price_idx=price_idx,
    )


def split_regions(
    lines: list[Line], boundary: BodyBoundary | None = None
) -> dict[Region, list[Line]]:
    """Tách thành 3 nhóm vị trí: TOP_LINES, BODY_LINES, BOTTOM_LINES."""
    boundary = boundary or detect_body_boundary(lines)
    return {
        Region.TOP: lines[: boundary.body_start_idx],
        Region.BODY: lines[boundary.body_start_idx : boundary.footer_start_idx],
        Region.BOTTOM: lines[boundary.footer_start_idx :],
    }
