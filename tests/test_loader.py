from pathlib import Path

from smart_receipt.loader import load_ocr_file, parse_ocr_line, receipt_id_from_path

DATA = Path(__file__).resolve().parent.parent / "data"


def test_text_with_commas_is_kept():
    box, warn = parse_ocr_line("1,2,3,2,3,4,1,4,TOTAL, INC GST,X", 1)
    assert warn is None
    assert box["text"] == "TOTAL, INC GST,X"


def test_bbox_uses_min_max_corners_in_any_order():
    box, _ = parse_ocr_line("100,50,10,50,10,20,100,20,X", 7)
    assert box == {"text": "X", "bbox": [10, 20, 100, 50], "line_no": 7}


def test_float_coordinates_are_rounded():
    box, _ = parse_ocr_line("1.4,2.6,5,2,5,9,1,9,X", 1)
    assert box["bbox"] == [1, 2, 5, 9]


def test_blank_line_is_silent():
    assert parse_ocr_line("   ", 3) == (None, None)


def test_missing_coordinates_warns():
    box, warn = parse_ocr_line("1,2,3,4,5,6", 14)
    assert box is None and warn.startswith("Line 14 skipped")


def test_non_numeric_coordinate_warns():
    box, warn = parse_ocr_line("1,x,3,4,5,6,7,8,TEXT", 2)
    assert box is None and warn == "Line 2 skipped: invalid coordinate format"


def test_nan_coordinate_rejected():
    box, warn = parse_ocr_line("nan,2,3,4,5,6,7,8,TEXT", 2)
    assert box is None and "invalid coordinate" in warn


def test_empty_text_warns():
    box, warn = parse_ocr_line("1,2,3,4,5,6,7,8,  ", 5)
    assert box is None and "empty text" in warn


def test_text_is_normalized():
    box, _ = parse_ocr_line("1,2,3,2,3,4,1,4,  TOTAL   2.6O ", 1)
    assert box["text"] == "TOTAL 2.60"


def test_load_sample_receipt():
    boxes, warnings = load_ocr_file(DATA / "sample_receipt.txt")
    assert warnings == []
    assert len(boxes) == 10
    assert boxes[0] == {"text": "F&P PHARMACY", "bbox": [60, 20, 420, 60], "line_no": 1}
    assert boxes[-1]["text"] == "32.60"


def test_malformed_lines_do_not_crash_and_keep_line_numbers():
    boxes, warnings = load_ocr_file(DATA / "sample_malformed.txt")
    assert [b["line_no"] for b in boxes] == [1, 5]
    assert len(warnings) == 2
    assert warnings[0].startswith("Line 2 skipped")
    assert warnings[1] == "Line 3 skipped: invalid coordinate format"


def test_crlf_and_bom(tmp_path):
    f = tmp_path / "A1.txt"
    f.write_bytes("\ufeff1,2,3,2,3,4,1,4,HELLO\r\n1,2,3,2,3,4,1,4,WORLD\r\n".encode("utf-8"))
    boxes, warnings = load_ocr_file(f)
    assert [b["text"] for b in boxes] == ["HELLO", "WORLD"] and warnings == []


def test_non_utf8_falls_back_with_warning(tmp_path):
    f = tmp_path / "A2.txt"
    f.write_bytes(b"1,2,3,2,3,4,1,4,CAF\xe9\n")
    boxes, warnings = load_ocr_file(f)
    assert boxes[0]["text"] == "CAFé" and "latin-1" in warnings[0]


def test_receipt_id():
    assert receipt_id_from_path("/x/y/X51005442361.txt") == "X51005442361"
