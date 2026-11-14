"""Module giả (stub) để khung pipeline chạy khi module thật chưa xong.

Mỗi stub có CHỮ KÝ giống module thật mà pipeline sẽ gọi (xem ``pipeline.STAGES``)
và trả về dữ liệu lấy từ ``SAMPLE_RECORD``. Khi đồng đội bàn giao module thật với
đúng tên module/hàm, pipeline tự dùng bản thật thay cho stub.

Chữ ký (hợp đồng giữa các module):

    splitter      build_lines(boxes)                  -> list[SemanticLine]      (Khôi)
    guardrail     check_receipt(lines)                -> guardrail dict          (Nguyên)
    header_footer extract_header_footer(lines)        -> dict store/date/...     (Khôi)
    item_parser   parse_items(body_lines)             -> list[dict item thô]     (Hà)
    categorizer   categorize(item_name)               -> (category, confidence)  (Thư)
    arithmetic    check_arithmetic(items, totals)     -> dict calculated/status  (Hà)
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

from .schema import CATEGORY_OTHER, STATUS_OK, sample_record


def stub_build_lines(boxes: List[dict]) -> List[Dict[str, Any]]:
    """Mỗi box thành một dòng, sắp theo (y_min, x_min), tất cả là BODY."""
    ordered = sorted(boxes, key=lambda b: (b["bbox"][1], b["bbox"][0]))
    return [
        {"line_index": i, "region": "BODY", "text": b["text"], "boxes": [b]}
        for i, b in enumerate(ordered)
    ]


def stub_check_receipt(lines: List[dict]) -> Dict[str, Any]:
    return sample_record()["guardrail"]


def stub_extract_header_footer(lines: List[dict]) -> Dict[str, Any]:
    s = sample_record()
    out = {k: s[k] for k in ("store", "date", "date_ambiguous")}
    out.update(s["totals"])
    del out["calculated_total"]
    return out


def stub_parse_items(body_lines: List[dict]) -> List[Dict[str, Any]]:
    """Item thô (chưa có category/confidence)."""
    keys = ("name", "quantity", "unit_price", "line_total")
    return [{k: it[k] for k in keys} for it in sample_record()["items"]]


def stub_categorize(item_name: str) -> Tuple[str, float]:
    for it in sample_record()["items"]:
        if it["name"] == item_name:
            return it["category"], it["confidence"]
    return CATEGORY_OTHER, 0.0


def stub_check_arithmetic(items: List[dict], totals: Dict[str, Any]) -> Dict[str, Any]:
    s = sample_record()
    return {
        "calculated_total": s["totals"]["calculated_total"],
        "extracted_total": s["totals"]["extracted_total"],
        "status": STATUS_OK,
        "warnings": [],
    }
