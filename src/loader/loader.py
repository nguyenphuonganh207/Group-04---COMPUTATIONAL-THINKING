"""Load file .txt OCR from SROIE and change into list of Normalized OCR Box.

Each raw line has the format::

    x1,y1,x2,y2,x3,y3,x4,y4,<text can contain comma ','>

Parse first 8 commas, keep 2 symmetric corners (upper left, bottom right) and normalize
text. Lines with wrong format will be skipped with a warning, but not crash the program.
"""
from __future__ import annotations

import logging
import math
import re
from pathlib import Path
from typing import List, NamedTuple, Optional, Tuple, Union

from ..normalizer.normalizer import normalize_text

logger = logging.getLogger(__name__)

PathLike = Union[str, Path]


class LoadResult(NamedTuple):
    """Result of loading file: ``boxes`` based on schema 2.1 and ``warnings`` for validation.warnings."""

    boxes: List[dict]
    warnings: List[str]


def receipt_id_from_path(path: PathLike) -> str:
    """receipt_id = file name without .txt (vd "X51005442361")."""
    return Path(path).stem


def parse_ocr_line(
    raw: str, line_no: int, normalize: bool = True
) -> Tuple[Optional[dict], Optional[str]]:
    """Parse a raw line.

    Return ``(box, None)`` if valid, ``(None, warning)`` if wrong format,
    or ``(None, None)`` if is a blank line.
    """
    line = raw.strip("\r\n")
    if not line.strip():
        return None, None

    parts = line.split(",", 8)  # part that can contain comma 
    if len(parts) < 9:
        return None, (
            f"Line {line_no} skipped: missing coordinates "
            "(expected 8 numbers followed by text)"
        )

    try:
        coords = []
        for p in parts[:8]:
            v = float(p.strip())
            if not math.isfinite(v):
                raise ValueError(p)
            coords.append(int(round(v)))
    except ValueError:
        return None, f"Line {line_no} skipped: invalid coordinate format"

    xs, ys = coords[0::2], coords[1::2]
    bbox = [min(xs), min(ys), max(xs), max(ys)]  # [x_min, y_min, x_max, y_max]

    text = normalize_text(parts[8]) if normalize else parts[8].strip()
    if not text:
        return None, f"Line {line_no} skipped: empty text"

    return {"text": text, "bbox": bbox, "line_no": line_no}, None


def _read_text(path: Path, warnings: List[str]) -> str:
    data = path.read_bytes()
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        warnings.append("File is not valid UTF-8; decoded as latin-1")
        return data.decode("latin-1")


def load_ocr_file(path: PathLike, normalize: bool = True) -> LoadResult:
    """Read file OCR -> ``LoadResult(boxes, warnings)``.

    ``line_no`` is the number of a line (1-based) of original file (including blank/ error line) to trace back.
    File-level error (file not available, cannot read file) will be raised; line-level errors will not.
    """
    path = Path(path)
    warnings: List[str] = []
    text = _read_text(path, warnings)

    boxes: List[dict] = []
    for line_no, raw in enumerate(re.split(r"\r\n|\n|\r", text), start=1):
        box, warning = parse_ocr_line(raw, line_no, normalize=normalize)
        if warning:
            logger.warning("%s: %s", path.name, warning)
            warnings.append(warning)
        if box:
            boxes.append(box)
    return LoadResult(boxes, warnings)
