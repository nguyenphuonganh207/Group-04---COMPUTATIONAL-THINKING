"""OCR receipt parsing, layout clustering, and 2-phase semantic splitting (W1-03)."""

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
from .line_clustering import cluster_boxes_into_lines
from .models import BoundingBox, Line
from .parser import parse_ocr_file, parse_ocr_text
from .semantic_routing import (
    SemanticZone,
    assign_semantic_zones,
    build_lines,
    classify_line_zone,
    is_footer_signature,
    is_header_signature_in_bottom,
)

__all__ = [
    "PRICE_END_RE",
    "BodyBoundary",
    "BodyStartMethod",
    "BoundingBox",
    "FooterStartMethod",
    "Line",
    "Region",
    "SemanticZone",
    "assign_semantic_zones",
    "build_lines",
    "classify_line_zone",
    "cluster_boxes_into_lines",
    "detect_body_boundary",
    "find_body_start",
    "find_footer_start",
    "is_footer_signature",
    "is_header_signature_in_bottom",
    "parse_ocr_file",
    "parse_ocr_text",
    "split_regions",
]
