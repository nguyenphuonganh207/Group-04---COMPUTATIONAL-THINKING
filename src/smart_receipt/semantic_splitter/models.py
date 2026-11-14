from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class BoundingBox:
    x_min: int
    y_min: int
    x_max: int
    y_max: int
    text: str

    @property
    def y_center(self) -> float:
        return (self.y_min + self.y_max) / 2.0

    @property
    def height(self) -> int:
        return self.y_max - self.y_min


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
