"""Pha 2 — Semantic Re-routing & Pipeline Entrypoint ``build_lines(boxes)`` (W1-03).

Sau khi Pha 1 (``detect_body_boundary``) khóa chặt khối ``BODY`` trong khoảng
``[body_start_idx, footer_start_idx)``, Pha 2 quét từng dòng nằm ngoài ``BODY``
(``Region.TOP`` và ``Region.BOTTOM``) để định tuyến lại theo chữ ký ngữ nghĩa về
3 vùng chuẩn của hợp đồng pipeline: ``HEADER``, ``BODY``, ``FOOTER``.
"""

from __future__ import annotations

import re
from enum import StrEnum
from typing import Any, Sequence

from .body_anchor import (
    BodyBoundary,
    Region,
    detect_body_boundary,
    has_money,
    is_footer_start,
    is_table_header,
)
from .line_clustering import cluster_boxes_into_lines, realign_right_column_prices
from .models import BoundingBox, Line


class SemanticZone(StrEnum):
    """Nhãn vùng ngữ nghĩa cuối cùng theo hợp đồng Schema."""

    HEADER = "HEADER"
    BODY = "BODY"
    FOOTER = "FOOTER"


# ---------------------------------------------------------------------------
# Biểu thức chính quy cho Pha 2 (Semantic Re-routing)
# ---------------------------------------------------------------------------

# 1. Dấu hiệu Ngày / Giờ thực tế (cứu ~21.1% train & ~15.3% test đặt Date ở đáy phiếu).
DATE_VALUE_RE = re.compile(
    r"\b\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4}\b"
    r"|\b\d{4}[/\-.]\d{1,2}[/\-.]\d{1,2}\b"
    r"|\b\d{1,2}\s*[-/]?\s*(?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[A-Z]*\s*[-/,]?\s*\d{2,4}\b",
    re.IGNORECASE,
)
TIME_VALUE_RE = re.compile(
    r"\b\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AP]\.?M\.?)?\b",
    re.IGNORECASE,
)

# 2. Dấu hiệu Giao dịch: mã hóa đơn, thu ngân, quầy, máy POS.
TRANSACTION_HEADER_RE = re.compile(
    r"\b(?:CASHIER|OPERATOR|SERVER|SALESPERSON|COUNTER|TERMINAL|STAFF)\b"
    r"|\b(?:PID|POS)\s*[:#]"
    r"|\b(?:INVOICE|INV|BILL|RECEIPT|DOC|DOCUMENT|TRN|TRANS|TOKEN|ORDER|SLIP)\s*(?:NO\.?|#|NUMBER|:)"
    r"|\bCLOS(?:ED)?\s+BILL\b"
    r"|\bDATE\s+TIME\b",
    re.IGNORECASE,
)

# 3. Dấu hiệu Cửa hàng / Pháp nhân / Đăng ký / Địa chỉ / Liên hệ.
STORE_HEADER_RE = re.compile(
    r"\b(?:SDN\.?\s*BHD\.?|BERHAD|ENTERPRISE|TRADING|RESTAURANT|RESTORAN|PHARMACY|PERNIAGAAN|KEDAI|PLT)\b"
    r"|\b(?:ROC|ROB|COMPANY\s+REG|CO\.?\s*NO|BR\s*NO|GST\s*(?:ID|NO|REG))\b"
    r"|\b(?:TEL|FAX|PHONE|HOTLINE|H/P|HP|EMAIL|E-MAIL|WEBSITE)\b"
    r"|\bWWW\.[A-Z0-9\-]+\.[A-Z]{2,}"
    r"|\b(?:JALAN|JLN|TAMAN|LORONG|PERSIARAN|LEBUH|SELANGOR|JOHOR|KUALA\s+LUMPUR|PENANG|PERAK|MELAKA|SABAH|SARAWAK)\b",
    re.IGNORECASE,
)

# 4. Câu cảm ơn / chính sách đổi trả ở cuối phiếu (không được đẩy lên HEADER dù có chữ
# RECEIPT, TAX INVOICE, DATE OF PURCHASE hay lặp lại tên công ty SDN BHD).
THANK_OR_POLICY_RE = re.compile(
    r"\b(?:THANK\s+YOU|THANKS|PLEASE\s+COME|COME\s+AGAIN|RETURNABLE|EXCHANGE\w*|REFUND\w*|"
    r"GOODS\s+SOLD|STRICTLY\s+NO|WITHIN\s+\d+\s+(?:DAYS?|MONTHS?)|KEEP\s+THIS|VISIT\s+US|"
    r"SHOPPING\s+AT|SHOPPING\s+WITH|DATE\s+OF\s+(?:RECEIPT|PURCHASE)|MUST\s+BE\s+MADE|"
    r"ORIGINAL\s+(?:TAX\s+)?(?:INVOICE|RECEIPT)|CHEQUES?\s+SHOULD|PAYABLE\s+TO|"
    r"HAVE\s+A\s+NICE|SEE\s+YOU|CUSTOMER\s+CARE|CUSTOMER\s+SERVICE|FEEDBACK)\b",
    re.IGNORECASE,
)

# Câu mở đầu lời cảm ơn dẫn sang tên cửa hàng ở dòng kế tiếp (VD: "THANK YOU FOR SHOPPING AT PASARAYA"
# rồi dòng dưới là "BORONG PINTAR SDN BHD").
_THANK_YOU_SHOPPING_PREFIX_RE = re.compile(
    r"\b(?:THANK\s+YOU|THANKS)\b.*\b(?:SHOPPING|VISIT\w*|PATRONAGE|SUPPORT)\b"
    r"|\bFOR\s+SHOPPING\s+(?:AT|WITH)\b"
    r"|\bPLEASE\s+COME\s+AGAIN\b",
    re.IGNORECASE,
)

# 5. Dấu hiệu Thanh toán / Tổng kết tài chính / Bảng thuế (luôn giữ ở FOOTER).
FOOTER_FINANCIAL_RE = re.compile(
    r"\b(?:SUB\s*-?\s*T[O0A]TAL|NET\s+TOTAL|GRAND\s+TOTAL|AMOUNT\s+DUE|TOTAL\s+SALES|"
    r"ROUNDING|ROUND(?:ED)?\s+ADJ|CASH\s+TENDER(?:ED)?|TENDER(?:ED)?|CHANGE\s*(:|RM)?|"
    r"GST\s+SUMMARY|TAX\s+SUMMARY|GST\s+ANALYSIS|INCLUSIVE\s+OF\s+GST|EXCLUDING\s+GST|"
    r"CUSTOMER'?S?\s+PAYMENT)\b",
    re.IGNORECASE,
)

# Từ khóa thanh toán đi kèm số tiền (dùng cho cả TOP và BOTTOM).
PAYMENT_WITH_MONEY_RE = re.compile(
    r"\b(?:CASH|CHANGE|TENDER(?:ED)?|VISA|MASTER\s*CARD|DEBIT|CREDIT\s+CARD|"
    r"DISCOUNT|ROUNDING|TAX|GST|SUB\s*-?\s*TOTAL|TOTAL)\b",
    re.IGNORECASE,
)


def _is_thank_you_continuation(lines: list[Line], idx: int) -> bool:
    """Kiểm tra dòng ``idx`` có nằm ngay sau câu ``THANK YOU FOR SHOPPING AT...`` không."""
    if idx <= 0:
        return False
    prev_text = lines[idx - 1].text
    return _THANK_YOU_SHOPPING_PREFIX_RE.search(prev_text) is not None


def is_footer_signature(lines: list[Line], idx: int) -> bool:
    """Kiểm tra dòng ``idx`` có mang chữ ký tổng tiền / thanh toán / thuế của ``FOOTER``."""
    text = lines[idx].text
    if is_table_header(text):
        return False
    if is_footer_start(lines, idx):
        return True
    if FOOTER_FINANCIAL_RE.search(text):
        return True
    if has_money(text) and PAYMENT_WITH_MONEY_RE.search(text):
        return True
    return False


def is_header_signature_in_bottom(lines: list[Line], idx: int) -> bool:
    """Kiểm tra dòng đang nằm ở ``BOTTOM`` có mang chữ ký ``HEADER`` để định tuyến ngược lên."""
    text = lines[idx].text

    # Tuyệt đối không đẩy dòng tổng tiền / thanh toán / bảng thuế lên HEADER.
    if is_footer_signature(lines, idx):
        return False

    # 1. Có ngày hoặc giờ giao dịch cụ thể (kể cả khi ghép chung câu policy trên cùng dòng).
    if DATE_VALUE_RE.search(text) or TIME_VALUE_RE.search(text):
        return True

    # Nếu là câu cảm ơn / chính sách đổi trả hoặc dòng tên công ty nối tiếp câu cảm ơn -> giữ ở FOOTER.
    if THANK_OR_POLICY_RE.search(text) or _is_thank_you_continuation(lines, idx):
        return False

    # 2. Có thông tin giao dịch (Cashier, Operator, Invoice No, Bill No, POS...)
    if TRANSACTION_HEADER_RE.search(text):
        return True

    # 3. Có thông tin cửa hàng / pháp nhân / mã đăng ký / địa chỉ / liên hệ.
    if STORE_HEADER_RE.search(text):
        return True

    return False


def classify_line_zone(
    lines: list[Line], idx: int, boundary: BodyBoundary
) -> SemanticZone:
    """Xác định nhãn ngữ nghĩa (``HEADER``, ``BODY``, ``FOOTER``) cho dòng ``idx``."""
    region = boundary.region_of(idx)
    if region == Region.BODY:
        return SemanticZone.BODY

    if region == Region.TOP:
        if is_footer_signature(lines, idx):
            return SemanticZone.FOOTER
        return SemanticZone.HEADER

    # region == Region.BOTTOM
    if is_header_signature_in_bottom(lines, idx):
        return SemanticZone.HEADER
    return SemanticZone.FOOTER


def assign_semantic_zones(
    lines: list[Line], boundary: BodyBoundary | None = None
) -> list[SemanticZone]:
    """Gán vùng ngữ nghĩa cuối cùng (Pha 1 + Pha 2) cho toàn bộ danh sách ``Line``."""
    if not lines:
        return []
    boundary = boundary or detect_body_boundary(lines)
    return [classify_line_zone(lines, idx, boundary) for idx in range(len(lines))]


def build_lines(
    boxes: Sequence[dict[str, Any] | BoundingBox],
) -> list[dict[str, Any]]:
    """Hợp đồng stage ``splitter`` (W1-03): từ danh sách ``boxes`` -> danh sách ``SemanticLine``.

    Parameters
    ----------
    boxes:
        Danh sách các OCR box đã chuẩn hóa từ ``loader.py``, mỗi phần tử có dạng
        ``{"text": str, "bbox": [x_min, y_min, x_max, y_max], "line_no": int}``
        (hoặc đối tượng ``BoundingBox``).

    Returns
    -------
    list[dict[str, Any]]:
        Danh sách ``SemanticLine`` theo đúng schema của ``pipeline.py``:
        ``{"line_index": int, "region": "HEADER"|"BODY"|"FOOTER", "text": str, "boxes": list[dict]}``.
    """
    if not boxes:
        return []

    bbox_objects = [BoundingBox.from_dict(b) for b in boxes if str(
        b.text if isinstance(b, BoundingBox) else b.get("text", "")
    ).strip()]
    if not bbox_objects:
        return []

    lines = cluster_boxes_into_lines(bbox_objects)
    boundary = detect_body_boundary(lines)
    zones = assign_semantic_zones(lines, boundary)

    body_lines = [line for line, zone in zip(lines, zones) if zone == SemanticZone.BODY]
    aligned_body_lines = realign_right_column_prices(body_lines)
    if aligned_body_lines is not body_lines:
        aligned = [
            (line, zone)
            for line, zone in zip(lines, zones)
            if zone != SemanticZone.BODY
        ]
        aligned.extend(
            (line, SemanticZone.BODY) for line in aligned_body_lines
        )
        aligned.sort(key=lambda item: item[0].y_center)
        lines, zones = [line for line, _ in aligned], [zone for _, zone in aligned]

    return [
        {
            "line_index": line_index,
            "region": str(zone),
            "text": line.text,
            "boxes": [box.to_dict() for box in line.bb],
        }
        for line_index, (line, zone) in enumerate(zip(lines, zones))
    ]
