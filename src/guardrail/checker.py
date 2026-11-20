"""Receipt Guardrail. Chấm điểm bằng chứng theo SMART-RECEIPT_SCHEMA.docx.

Điểm (tối đa 8): TOTAL + số tiền cùng dòng +3 | ngày +1 | dòng kết thúc bằng giá thẳng lề phải
+1/dòng, tối đa +3 | từ khóa thuế GST/VAT/SST +1.
Chấp nhận khi: điểm >= 5, có >= 1 dòng hàng, có dòng TOTAL kèm số tiền, và không phải sao kê.
Trả về {"is_receipt": bool, "score": int, "reasons": list[str]} (reasons rỗng khi được chấp nhận).

Trọng số là giả định, chỉnh trên dữ liệu dev -> chỉ cần sửa các hằng số W_* bên dưới.
Lưu ý: regex luôn viết dạng raw string; test_regex_sources_have_no_control_chars bảo vệ điều này.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

W_TOTAL, W_DATE, W_ALIGN_MAX, W_TAX = 3, 1, 3, 1  # trọng số giả định

SUBTOTAL_RE = re.compile(r"\bSUB[\s-]*TOTAL\b", re.I)  # SUBTOTAL không phải tổng phải trả
TOTAL_AMOUNT_RE = re.compile(
    r"\b(?:GRAND\s+|NETT\s+)?TOTAL\b(?!\s*(?:QTY|QUANTITY|ITEMS?|PCS|UNITS?)\b).*?(?<!\d)\d{1,5}[.,]\d{2}\b",
    re.I,
)
DATE_RE = re.compile(
    r"(?<!\d)(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}[/-]\d{1,2}[/-]\d{1,2}"
    r"|\d{1,2}\s+(?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[A-Z]*\s+\d{2,4})(?!\d)",
    re.I,
)
TAX_KW_RE = re.compile(r"(?<![A-Z])(?:GST|VAT|SST)(?![A-Z])", re.I)
PRICE_END_RE = re.compile(r"(?<!\d)\d{1,5}[.,]\d{2}\s*(?:\(?[A-Z]{1,3}\)?|\*)?$")
NON_ITEM_RE = re.compile(
    r"\b(?:SUB[\s-]*TOTAL|TOTAL|CASH|CHANGE|TENDER|VISA|MASTER(?:CARD)?|AMEX|DEBIT|CREDIT|PAYMENT|PAID"
    r"|BALANCE|DUE|TAX|ROUND(?:ING)?|DISCOUNT)\b|(?<![A-Z])(?:GST|VAT|SST)(?![A-Z])",
    re.I,
)
# Dấu hiệu sao kê / chứng từ không phải hóa đơn bán lẻ
NON_RECEIPT_RE = re.compile(
    r"STATEMENT\s+OF\s+ACCOUNT|PREVIOUS\s+BALANCE|OUTSTANDING\s+BALANCE|BALANCE\s+B/?F", re.I)
REQUIRE_TOTAL = True  # phải có TOTAL kèm số tiền; đặt False nếu làm mất quá nhiều hóa đơn dev

# Dòng hàng chỉ có mã / số lượng / giá (tên hàng nằm ở dòng kế bên)
PRICE_TOKEN_RE = re.compile(r"^\d{1,5}[.,]\d{2}$")
NUM_TOKEN_RE = re.compile(r"^\d{1,6}(?:[.,]\d+)?$")
CODE_TOKEN_RE = re.compile(r"^[A-Z]{0,3}\d{3,}[A-Z0-9]*$", re.I)
FLAG_TOKENS = {"X", "@", "*", "SR", "S", "T", "Z", "ZR", "ZRL", "TX", "ST", "SF", "A", "C", "K", "ES"}
MIN_CODED = 1  # nếu mẫu âm lọt thì tăng lên 2


def _right_x(line: Dict[str, Any]) -> Optional[int]:
    xs = [b["bbox"][2] for b in line.get("boxes") or []
          if isinstance(b, dict) and isinstance(b.get("bbox"), (list, tuple)) and len(b["bbox"]) >= 4]
    return max(xs) if xs else None


def _is_item_text(text: str) -> bool:
    """Dòng kết thúc bằng giá (đã kiểm tra), không phải dòng tổng/thuế/thanh toán, có >= 2 chữ cái ở phần tên."""
    if NON_ITEM_RE.search(text):
        return False
    return sum(c.isalpha() for c in PRICE_END_RE.sub("", text)) >= 2


def _is_coded_item_text(text: str) -> bool:
    """Dòng hàng chỉ có mã/số lượng/giá, vd: E8318 1 80.91 80.91 SR."""
    if NON_ITEM_RE.search(text) or DATE_RE.search(text):
        return False
    toks = text.replace("$", " ").split()
    if len(toks) < 2:
        return False
    n_price = 0
    for k, t in enumerate(toks):
        if PRICE_TOKEN_RE.match(t):
            n_price += 1
        elif NUM_TOKEN_RE.match(t) or t.upper() in FLAG_TOKENS or (k == 0 and CODE_TOKEN_RE.match(t)):
            continue
        else:
            return False
    return n_price >= 2


def _is_item_description(text: str) -> bool:
    """Tên hàng khi OCR tách tên hàng và giá thành hai dòng: nhiều chữ, không có giá cuối dòng."""
    text = text.strip()
    if not text or NON_ITEM_RE.search(text) or DATE_RE.search(text) or PRICE_END_RE.search(text):
        return False
    return sum(c.isalpha() for c in text) >= 4


def _is_price_only_line(text: str) -> bool:
    """Dòng giá/số lượng đứng riêng (vd: 1 X 11.9000 11.90 SR): có giá cuối dòng, gần như không có chữ."""
    if NON_ITEM_RE.search(text) or not PRICE_END_RE.search(text):
        return False
    return sum(c.isalpha() for c in PRICE_END_RE.sub("", text)) <= 3


def _region(line: Dict[str, Any]) -> str:
    return str(line.get("region", "BODY")).strip().upper()


def check_receipt(lines: List[Dict[str, Any]], min_score: int = 5, right_margin_tol: int = 25) -> Dict[str, Any]:
    valid = [l for l in (lines or []) if isinstance(l, dict)]

    # Tên hàng nằm một dòng, dòng giá nằm trong 1-2 dòng BODY kế tiếp
    body_text = [str(l.get("text", "")).strip() for l in valid if _region(l) == "BODY"]
    n_split = 0
    for i, text in enumerate(body_text):
        if _is_item_description(text) and any(_is_price_only_line(t) for t in body_text[i + 1:i + 7]):
            n_split += 1

    total = date = tax = statement = False
    edges: List[int] = []
    n_price = n_items = n_coded = 0
    for idx, line in enumerate(valid):
        text = str(line.get("text", "")).strip()
        if not text:
            continue

        # OCR có thể tách nhãn TOTAL và số tiền thành hai dòng.
        total_window = " ".join(
            [text] + [
                str(item.get("text", "")).strip()
                for item in valid[idx + 1:idx + 3]
            ]
        )
        total_window = SUBTOTAL_RE.sub(" ", total_window)
        total = total or bool(TOTAL_AMOUNT_RE.search(total_window))
        date = date or bool(DATE_RE.search(text))
        tax = tax or bool(TAX_KW_RE.search(text))
        statement = statement or bool(NON_RECEIPT_RE.search(text))
        if PRICE_END_RE.search(text):
            n_price += 1
            x = _right_x(line)
            if x is not None:
                edges.append(x)
            # Dòng hàng nằm ở BODY; thiếu region thì không loại.
            if _region(line) == "BODY":
                if _is_item_text(text):
                    n_items += 1
                elif _is_coded_item_text(text):
                    n_coded += 1
    n_items += n_split

    # Số dòng giá thẳng lề phải = cụm lớn nhất có mép phải chênh <= right_margin_tol (không có bbox: tính mọi dòng giá).
    aligned = min(W_ALIGN_MAX, max((sum(abs(e - a) <= right_margin_tol for e in edges) for a in edges), default=n_price))
    score = (W_TOTAL if total else 0) + (W_DATE if date else 0) + aligned + (W_TAX if tax else 0)
    has_item = n_items >= 1 or n_coded >= MIN_CODED
    is_receipt = (score >= min_score and has_item
                  and (total or not REQUIRE_TOTAL) and not statement)
    if is_receipt:
        return {"is_receipt": True, "score": score, "reasons": []}

    reasons = [
        f"Score {score}/8 meets threshold ({min_score}), but rejected because no item line was found"
        if score >= min_score
        else f"Insufficient evidence score: {score}/8 (minimum {min_score} required)"
    ]
    if not total:
        reasons.append(f"Missing TOTAL keyword with monetary amount (+{W_TOTAL})")
    if not date:
        reasons.append(f"Missing transaction date (+{W_DATE})")
    if aligned < W_ALIGN_MAX:
        reasons.append(f"Only {aligned}/{W_ALIGN_MAX} right-aligned price-ending lines detected (+{aligned}/{W_ALIGN_MAX})")
    if not tax:
        reasons.append(f"Missing tax keyword (GST/VAT/SST) (+{W_TAX})")
    if not has_item:
        reasons.append("No valid item line detected (minimum 1 required)")
    if has_item and score >= min_score:
        reasons[0] = (f"Score {score}/8 meets threshold ({min_score}), but rejected: "
                      "no TOTAL amount found or document looks like a statement")
    return {"is_receipt": False, "score": score, "reasons": reasons}


# Tên mà tests/test_guardrail.py đang dùng
NON_ITEM_LINE_RE = NON_ITEM_RE


def _has_total_amount(text: str) -> bool:
    return bool(TOTAL_AMOUNT_RE.search(SUBTOTAL_RE.sub(" ", text)))


def _is_item_like_line(text: str) -> bool:
    return bool(PRICE_END_RE.search(text)) and _is_item_text(text)
