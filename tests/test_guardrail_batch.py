from pathlib import Path

from scripts.guardrail_batch_check import evaluate_file, load_ocr
from guardrail.splits import load_nguyen_splits

ROOT = Path(__file__).resolve().parents[1]


def _ocr_row(text: str, right: int = 100) -> str:
    return f"0,0,{right},0,{right},10,0,10,{text}"


def test_load_ocr_keeps_valid_rows_and_reports_malformed_rows(tmp_path: Path):
    source = tmp_path / "sample.txt"
    source.write_text(
        _ocr_row("COFFEE LATTE 4.50") + "\nnot an OCR row\n",
        encoding="utf-8",
    )

    lines, errors = load_ocr(source)

    assert len(lines) == 1
    assert lines[0]["text"] == "COFFEE LATTE 4.50"
    assert len(errors) == 1
    assert "line 2" in errors[0]


def test_load_ocr_falls_back_for_non_utf8_text_and_reports_review_issue(tmp_path: Path):
    source = tmp_path / "legacy-encoding.txt"
    source.write_bytes(_ocr_row("CAFE \xa3 4.50").encode("latin-1"))

    lines, errors = load_ocr(source)

    assert lines[0]["text"] == "CAFE \xa3 4.50"
    assert len(errors) == 1
    assert "latin-1 fallback" in errors[0]


def test_malformed_ocr_is_marked_for_review(tmp_path: Path):
    source = tmp_path / "receipt.txt"
    source.write_text(
        "not an OCR row\n"
        + "\n".join([
            _ocr_row("DATE 2025-01-05"),
            _ocr_row("COFFEE LATTE 4.50"),
            _ocr_row("CAKE SLICE 5.00"),
            _ocr_row("TEA POT 5.40"),
            _ocr_row("GST 1.00"),
            _ocr_row("TOTAL 14.90"),
        ]),
        encoding="utf-8",
    )

    result = evaluate_file(source)

    assert result["status"] == "NEEDS_REVIEW"
    assert result["is_receipt"] is True
    assert result["ocr_parse_errors"] == 1
    assert result["score"] >= 5


def test_missing_ocr_file_is_reported_as_processing_error(tmp_path: Path):
    result = evaluate_file(tmp_path / "missing.txt")

    assert result["status"] == "PROCESSING_ERROR"
    assert result["is_receipt"] == ""
    assert "Could not read OCR file" in result["errors"]


def test_nguyen_evaluation_split_is_complete_and_has_no_leakage():
    dev_ids, test_ids = load_nguyen_splits(ROOT)

    assert len(dev_ids) == 120
    assert len(test_ids) == 80
    assert set(dev_ids).isdisjoint(test_ids)