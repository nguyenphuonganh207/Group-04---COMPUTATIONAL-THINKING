"""OCR receipt parsing and layout helpers."""

from .models import BoundingBox, Line
from .parser import parse_ocr_file, parse_ocr_text
from .line_clustering import cluster_boxes_into_lines
from .body_anchor import (
    PRICE_END_RE,
    BodyBoundary,
    BodyStartMethod,
    FooterStartMethod,
    Region,
    detect_body_boundary,
    find_body_start,
    find_footer_start,
    split_regions,
)

__all__ = [
    "PRICE_END_RE",
    "BodyBoundary",
    "BodyStartMethod",
    "BoundingBox",
    "FooterStartMethod",
    "Line",
    "Region",
    "cluster_boxes_into_lines",
    "detect_body_boundary",
    "find_body_start",
    "find_footer_start",
    "parse_ocr_file",
    "parse_ocr_text",
    "split_regions",
]
