"""Schema bản ghi chung (Unified Data Schema & Pipeline Contract).

Mọi module phải tuân theo tên trường/kiểu dữ liệu ở đây:

* JSON UTF-8; tiền là ``int`` theo đơn vị nhỏ nhất (2.60 -> 260).
* Giá trị không xác định -> ``None`` (không dùng "" hay 0).
* bbox = ``[x_min, y_min, x_max, y_max]``.
"""
from __future__ import annotations

import copy
import re
from typing import Any, Dict, List, Optional

STATUS_OK = "OK"
STATUS_NEEDS_REVIEW = "NEEDS_REVIEW"
STATUS_REJECTED = "REJECTED"
VALID_STATUSES = (STATUS_OK, STATUS_NEEDS_REVIEW, STATUS_REJECTED)

REGIONS = ("HEADER", "BODY", "FOOTER")
CATEGORY_OTHER = "Other"

RECORD_KEYS = (
    "receipt_id", "guardrail", "store", "date", "date_ambiguous",
    "items", "totals", "validation",
)
ITEM_KEYS = ("name", "quantity", "unit_price", "line_total", "category", "confidence")
TOTALS_KEYS = (
    "subtotal", "tax", "discount", "rounding",
    "extracted_total", "total_candidates", "calculated_total",
)

#: Bản ghi mẫu dùng làm mock input/output
SAMPLE_RECORD: Dict[str, Any] = {
    "receipt_id": "X51005442361",
    "guardrail": {"is_receipt": True, "score": 7, "reasons": []},
    "store": "F&P PHARMACY",
    "date": "03/04/18",
    "date_ambiguous": True,
    "items": [
        {"name": "PANADOL ACTIFAST 10S", "quantity": 2, "unit_price": 1250,
         "line_total": 2500, "category": "06", "confidence": 0.92},
        {"name": "MINERAL WATER 500ML", "quantity": 1, "unit_price": 260,
         "line_total": 260, "category": "01", "confidence": 0.88},
        {"name": "MYSTERY ITEM XYZ", "quantity": 1, "unit_price": 500,
         "line_total": 500, "category": "Other", "confidence": 0.30},
    ],
    "totals": {
        "subtotal": 3260, "tax": 0, "discount": 0, "rounding": 0,
        "extracted_total": 3260, "total_candidates": [3260], "calculated_total": 3260,
    },
    "validation": {
        "status": STATUS_OK,
        "warnings": [
            "Line 14 skipped: invalid coordinate format",
            "Date 03/04/18 is ambiguous (DD/MM/YY vs MM/DD/YY)",
        ],
    },
}


def sample_record() -> Dict[str, Any]:
    """Bản sao độc lập của bản ghi mẫu."""
    return copy.deepcopy(SAMPLE_RECORD)


def empty_record(receipt_id: str) -> Dict[str, Any]:
    """Bản ghi rỗng đúng schema (dùng làm điểm xuất phát / khi bị từ chối)."""
    return {
        "receipt_id": receipt_id,
        "guardrail": {"is_receipt": False, "score": 0, "reasons": []},
        "store": None,
        "date": None,
        "date_ambiguous": False,
        "items": [],
        "totals": {
            "subtotal": None, "tax": 0, "discount": 0, "rounding": 0,
            "extracted_total": None, "total_candidates": [], "calculated_total": 0,
        },
        "validation": {"status": STATUS_REJECTED, "warnings": []},
    }


# --------------------------------------------------------------------------- #
# Kiểm tra bản ghi
# --------------------------------------------------------------------------- #
def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_str_list(v: Any) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def validate_record(rec: Any) -> List[str]:
    """Kiểm tra một bản ghi cuối theo schema. Trả về danh sách lỗi (rỗng = hợp lệ)."""
    errs: List[str] = []
    if not isinstance(rec, dict):
        return ["record must be an object"]

    missing = [k for k in RECORD_KEYS if k not in rec]
    extra = [k for k in rec if k not in RECORD_KEYS]
    if missing:
        errs.append(f"missing keys: {missing}")
    if extra:
        errs.append(f"unexpected keys: {extra}")
    if missing:
        return errs

    if not isinstance(rec["receipt_id"], str) or not rec["receipt_id"]:
        errs.append("receipt_id must be a non-empty string")

    g = rec["guardrail"]
    if not isinstance(g, dict):
        errs.append("guardrail must be an object")
        g = {}
    else:
        if not isinstance(g.get("is_receipt"), bool):
            errs.append("guardrail.is_receipt must be bool")
        if not _is_int(g.get("score")) or not 0 <= g["score"] <= 8:
            errs.append("guardrail.score must be int in 0..8")
        if not _is_str_list(g.get("reasons")):
            errs.append("guardrail.reasons must be list[str]")

    for k in ("store", "date"):
        if rec[k] is not None and not isinstance(rec[k], str):
            errs.append(f"{k} must be string or null")
        elif rec[k] == "":
            errs.append(f"{k} must be null, not empty string")
    if not isinstance(rec["date_ambiguous"], bool):
        errs.append("date_ambiguous must be bool")

    items = rec["items"]
    if not isinstance(items, list):
        errs.append("items must be a list")
        items = []
    for i, it in enumerate(items):
        p = f"items[{i}]"
        if not isinstance(it, dict):
            errs.append(f"{p} must be an object")
            continue
        for k in ITEM_KEYS:
            if k not in it:
                errs.append(f"{p}.{k} missing")
        if not isinstance(it.get("name"), str):
            errs.append(f"{p}.name must be string")
        if not _is_num(it.get("quantity")):
            errs.append(f"{p}.quantity must be int or float")
        for k in ("unit_price", "line_total"):
            if not _is_int(it.get(k)):
                errs.append(f"{p}.{k} must be int (smallest currency unit)")
        cat = it.get("category")
        if not isinstance(cat, str) or not (cat == CATEGORY_OTHER or re.fullmatch(r"\d{2}", cat)):
            errs.append(f'{p}.category must be a 2-digit COICOP code or "Other"')
        conf = it.get("confidence")
        if not _is_num(conf) or not 0.0 <= conf <= 1.0:
            errs.append(f"{p}.confidence must be a number in 0.0..1.0")

    t = rec["totals"]
    if not isinstance(t, dict):
        errs.append("totals must be an object")
        t = {}
    else:
        for k in TOTALS_KEYS:
            if k not in t:
                errs.append(f"totals.{k} missing")
        for k in ("subtotal", "extracted_total"):
            if k in t and t[k] is not None and not _is_int(t[k]):
                errs.append(f"totals.{k} must be int or null")
        for k in ("tax", "discount", "rounding", "calculated_total"):
            if k in t and not _is_int(t[k]):
                errs.append(f"totals.{k} must be int")
        tc = t.get("total_candidates")
        if "total_candidates" in t and not (isinstance(tc, list) and all(_is_int(x) for x in tc)):
            errs.append("totals.total_candidates must be list[int]")

    v = rec["validation"]
    if not isinstance(v, dict):
        errs.append("validation must be an object")
        v = {}
    else:
        if v.get("status") not in VALID_STATUSES:
            errs.append(f"validation.status must be one of {VALID_STATUSES}")
        if not _is_str_list(v.get("warnings")):
            errs.append("validation.warnings must be list[str]")

    # Ràng buộc chéo giữa các trường.
    if g.get("is_receipt") is False or v.get("status") == STATUS_REJECTED:
        if g.get("is_receipt") is not False or v.get("status") != STATUS_REJECTED:
            errs.append("is_receipt=False and status=REJECTED must go together")
        if items:
            errs.append("REJECTED record must have items == []")
        for k in ("store", "date"):
            if rec[k] is not None:
                errs.append(f"REJECTED record must have {k} == null")
        if isinstance(t, dict) and t.get("extracted_total") is not None:
            errs.append("REJECTED record must have totals.extracted_total == null")
    return errs


def is_valid_record(rec: Any) -> bool:
    return not validate_record(rec)
