from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class BoundingBox:
    x_min: int
    y_min: int
    x_max: int
    y_max: int
    text: str
    raw: dict[str, Any] | None = field(default=None, compare=False, repr=False)

    @property
    def y_center(self) -> float:
        return (self.y_min + self.y_max) / 2.0

    @property
    def height(self) -> int:
        return self.y_max - self.y_min

    @classmethod
    def from_dict(cls, box: dict[str, Any] | "BoundingBox") -> "BoundingBox":
        if isinstance(box, cls):
            return box
        bbox = box["bbox"]
        x_min, y_min, x_max, y_max = (int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3]))
        text = str(box.get("text", "")).strip()
        return cls(x_min=x_min, y_min=y_min, x_max=x_max, y_max=y_max, text=text, raw=box)

    def to_dict(self) -> dict[str, Any]:
        if self.raw is not None:
            return dict(self.raw)
        return {
            "text": self.text,
            "bbox": [self.x_min, self.y_min, self.x_max, self.y_max],
        }


@dataclass(slots=True)
class Line:
    """Một dòng OCR gồm các bounding boxes và text ghép trái sang phải."""

    bb: list[BoundingBox] = field(default_factory=list)
    text: str = ""

    @property
    def y_center(self) -> float:
        if not self.bb:
            return 0.0
        return sum(box.y_center for box in self.bb) / len(self.bb)

    def add_box(self, box: BoundingBox) -> None:
        self.bb.append(box)
        self.bb.sort(key=lambda item: item.x_min)
        self.text = " ".join(item.text.strip() for item in self.bb if item.text.strip())
