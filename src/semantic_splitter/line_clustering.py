from statistics import median

from .models import BoundingBox, Line


def cluster_boxes_into_lines(boxes: list[BoundingBox]) -> list[Line]:
    """Group boxes by vertical center, using the receipt design's median-height rule."""
    if not boxes:
        return []

    typical_height = median(box.height for box in boxes if box.height > 0) or 1
    threshold = 0.5 * typical_height
    ordered = sorted(boxes, key=lambda box: (box.y_center, box.x_min))
    lines: list[Line] = []

    for box in ordered:
        if not lines or abs(box.y_center - lines[-1].y_center) > threshold:
            lines.append(Line())
        lines[-1].add_box(box)

    return lines
