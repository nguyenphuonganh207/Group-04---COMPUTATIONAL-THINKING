from __future__ import annotations

from pathlib import Path

from .models import BoundingBox


def parse_ocr_text(content: str) -> list[BoundingBox]:
    """Parse OCR rows in 4-coordinate bbox or 8-coordinate quadrilateral format."""
    boxes: list[BoundingBox] = []
    for line_number, raw_line in enumerate(content.splitlines(), start=1):
        if not raw_line.strip():
            continue
        parts = raw_line.split(",")

        def parse_integer_prefix(length: int) -> list[int] | None:
            if len(parts) < length:
                return None
            try:
                return [int(value.strip()) for value in parts[:length]]
            except ValueError:
                return None

        coordinates = parse_integer_prefix(8)
        if coordinates is not None:
            text = ",".join(parts[8:]).strip()
        else:
            coordinates = parse_integer_prefix(4)
            if coordinates is None or len(parts) <= 4:
                raise ValueError(
                    f"Dòng {line_number}: cần 4 hoặc 8 tọa độ, sau đó là text"
                )
            text = ",".join(parts[4:]).strip()

        if len(coordinates) == 4:
            x_min, y_min, x_max, y_max = coordinates
        else:
            xs, ys = coordinates[::2], coordinates[1::2]
            x_min, y_min, x_max, y_max = min(xs), min(ys), max(xs), max(ys)
        if x_max < x_min or y_max < y_min:
            raise ValueError(f"Dòng {line_number}: tọa độ max phải >= tọa độ min")
        boxes.append(BoundingBox(x_min, y_min, x_max, y_max, text))
    return boxes


def parse_ocr_file(path: str | Path, encoding: str = "utf-8") -> list[BoundingBox]:
    file_path = Path(path)
    try:
        content = file_path.read_text(encoding=encoding)
    except UnicodeDecodeError:
        content = file_path.read_text(encoding="latin-1")
    return parse_ocr_text(content)
