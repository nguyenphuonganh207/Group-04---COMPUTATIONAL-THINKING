import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from header_footer import extract_header_footer
from semantic_splitter import (
    assign_semantic_zones,
    build_lines,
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
    zone_counts: Counter[str] = Counter()
    rerouted_bottom_to_header = 0
    empty_body: list[str] = []
    missing_store: list[str] = []
    missing_date: list[str] = []
    missing_total: list[str] = []
    ambiguous_dates = 0

    for receipt_index, input_path in enumerate(input_files, start=1):
        boxes = parse_ocr_file(input_path)
        lines = cluster_boxes_into_lines(boxes)
        boundary = detect_body_boundary(lines)
        zones = assign_semantic_zones(lines, boundary)
        semantic_lines = build_lines(boxes)
        hf = extract_header_footer(semantic_lines)

        body_methods[boundary.body_start_method] += 1
        footer_methods[boundary.footer_start_method] += 1
        if not boundary.has_body:
            empty_body.append(input_path.name)
        if not hf["store"]:
            missing_store.append(input_path.name)
        if not hf["date"]:
            missing_date.append(input_path.name)
        if hf["extracted_total"] is None:
            missing_total.append(input_path.name)
        if hf["date_ambiguous"]:
            ambiguous_dates += 1

        output_path = result_dir / f"receipt_{receipt_index}.txt"
        with output_path.open("w", encoding="utf-8") as output_file:
            output_file.write(
                f"# source={input_path.name} "
                f"body=[{boundary.body_start_idx + 1}, {boundary.footer_start_idx + 1}) "
                f"body_start={boundary.body_start_method} "
                f"footer_start={boundary.footer_start_method}\n"
            )
            output_file.write(
                f"# store={hf['store']!r} "
                f"date={hf['date']!r} "
                f"date_ambiguous={hf['date_ambiguous']} "
                f"extracted_total={hf['extracted_total']} "
                f"candidates={hf['total_candidates']} "
                f"subtotal={hf['subtotal']} tax={hf['tax']} "
                f"discount={hf['discount']} rounding={hf['rounding']}\n"
            )
            for line_index, (line, zone) in enumerate(zip(lines, zones)):
                boxes_text = ", ".join(
                    f"({box.x_min},{box.y_min},{box.x_max},{box.y_max})"
                    for box in line.bb
                )
                region = boundary.region_of(line_index)
                zone_counts[str(zone)] += 1
                if region == "BOTTOM" and zone == "HEADER":
                    rerouted_bottom_to_header += 1
                output_file.write(
                    f"L{line_index + 1:03} | {region:<6} -> {zone:<6} | [{boxes_text}] | {line.text}\n"
                )

    print(f"Đã xử lý {len(input_files)} file; kết quả lưu tại {result_dir}")
    print(f"Mỏ neo body_start: {dict(body_methods)}")
    print(f"Mỏ neo footer_start: {dict(footer_methods)}")
    print(f"Thống kê vùng ngữ nghĩa (SemanticZone): {dict(zone_counts)}")
    print(f"Số dòng ở BOTTOM được định tuyến về HEADER (Pha 2): {rerouted_bottom_to_header}")
    print(f"Số file BODY rỗng: {len(empty_body)} {empty_body[:10]}")
    print(
        f"Trích xuất Header/Footer: store={len(input_files) - len(missing_store)}/{len(input_files)}, "
        f"date={len(input_files) - len(missing_date)}/{len(input_files)} "
        f"(ambiguous={ambiguous_dates}), "
        f"total={len(input_files) - len(missing_total)}/{len(input_files)}"
    )


if __name__ == "__main__":
    main()
