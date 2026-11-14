import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from smart_receipt.semantic_splitter import (
    cluster_boxes_into_lines,
    detect_body_boundary,
    parse_ocr_file,
)


def main():
    project_dir = Path(__file__).parent
    data_dir = project_dir / "data"
    result_dir = project_dir / "result"
    input_files = sorted(data_dir.glob("*.txt"))
    result_dir.mkdir(parents=True, exist_ok=True)

    if not input_files:
        print(f"Không tìm thấy file .txt trong {data_dir}")
        return

    body_methods: Counter[str] = Counter()
    footer_methods: Counter[str] = Counter()
    empty_body: list[str] = []

    for receipt_index, input_path in enumerate(input_files, start=1):
        boxes = parse_ocr_file(input_path)
        lines = cluster_boxes_into_lines(boxes)
        boundary = detect_body_boundary(lines)
        body_methods[boundary.body_start_method] += 1
        footer_methods[boundary.footer_start_method] += 1
        if not boundary.has_body:
            empty_body.append(input_path.name)

        output_path = result_dir / f"receipt_{receipt_index}.txt"
        with output_path.open("w", encoding="utf-8") as output_file:
            output_file.write(
                f"# source={input_path.name} "
                f"body=[{boundary.body_start_idx + 1}, {boundary.footer_start_idx + 1}) "
                f"body_start={boundary.body_start_method} "
                f"footer_start={boundary.footer_start_method}\n"
            )
            for line_index, line in enumerate(lines):
                boxes_text = ", ".join(
                    f"({box.x_min},{box.y_min},{box.x_max},{box.y_max})"
                    for box in line.bb
                )
                region = boundary.region_of(line_index)
                output_file.write(
                    f"L{line_index + 1:03} | {region:<6} | [{boxes_text}] | {line.text}\n"
                )

    print(f"Đã xử lý {len(input_files)} file; kết quả lưu tại {result_dir}")
    print(f"Mỏ neo body_start: {dict(body_methods)}")
    print(f"Mỏ neo footer_start: {dict(footer_methods)}")
    print(f"Số file BODY rỗng: {len(empty_body)} {empty_body[:10]}")


if __name__ == "__main__":
    main()
