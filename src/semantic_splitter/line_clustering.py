import re
from statistics import median

from .models import BoundingBox, Line

_PRICE_BOX = re.compile(r"-?\d+[.,]\d{2}-?$")
_INTEGER_BOX = re.compile(r"\d{1,3}$")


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


def realign_right_column_prices(lines: list[Line]) -> list[Line]:
    """Align right-column prices to item rows when a price is split onto its own line."""
    if not any(
        line.bb
        and _PRICE_BOX.fullmatch(line.text.strip())
        and all(_PRICE_BOX.fullmatch(box.text.strip()) for box in line.bb)
        for line in lines
    ):
        return lines

    groups = [list(line.bb) for line in lines]
    boxes = [box for group in groups for box in group]
    if not boxes:
        return lines

    typical_height = median(box.height for box in boxes if box.height > 0) or 1
    left = min(box.x_min for box in boxes)
    right = max(box.x_max for box in boxes)
    price_column = left + 0.7 * (right - left)
    decimals = [
        box
        for box in boxes
        if _PRICE_BOX.fullmatch(box.text) and box.x_min >= price_column
    ]
    if len(decimals) < 2:
        return lines

    movable_ids = {id(box) for box in decimals}
    integer_boxes = [
        box
        for box in boxes
        if _INTEGER_BOX.fullmatch(box.text) and box.x_min >= price_column
    ]
    for index, first in enumerate(integer_boxes):
        for second in integer_boxes[index + 1 :]:
            horizontal_gap = max(
                0,
                max(first.x_min, second.x_min) - min(first.x_max, second.x_max),
            )
            if (
                horizontal_gap <= typical_height
                and abs(first.y_center - second.y_center) <= 0.35 * typical_height
            ):
                movable_ids.update((id(first), id(second)))

    movable: list[tuple[int, BoundingBox]] = []
    for index, group in enumerate(groups):
        retained = []
        for box in group:
            if id(box) in movable_ids:
                movable.append((index, box))
            else:
                retained.append(box)
        groups[index] = retained

    text_indices = [index for index, group in enumerate(groups) if group]
    if not text_indices:
        return lines

    anchors = {
        index: max(box.y_max for box in groups[index]) for index in text_indices
    }
    threshold = 0.7 * typical_height
    for source_index, box in movable:
        target_index = min(
            text_indices, key=lambda index: abs(box.y_max - anchors[index])
        )
        target_distance = abs(box.y_max - anchors[target_index])
        source_anchor = anchors.get(source_index)
        source_distance = (
            abs(box.y_max - source_anchor)
            if source_anchor is not None
            else float("inf")
        )
        if target_distance <= threshold and (
            source_anchor is None or target_distance < source_distance
        ):
            groups[target_index].append(box)
        else:
            groups[source_index].append(box)

    aligned = []
    for group in groups:
        if not group:
            continue
        line = Line()
        for box in group:
            line.add_box(box)
        aligned.append(line)
    return sorted(aligned, key=lambda line: median(box.y_center for box in line.bb))
