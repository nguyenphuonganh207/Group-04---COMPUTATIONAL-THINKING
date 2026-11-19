import json
from pathlib import Path
from item_parser.report import (
    evaluate_dataset,
    format_report,
    load_predictions,
    main,
)

FIXTURES = Path(__file__).parent / "fixtures"
TRUTH = FIXTURES / "sample_truth.json"
PREDICTIONS = FIXTURES / "sample_predictions"

def _summary():
    truth = json.loads(TRUTH.read_text(encoding="utf-8"))
    return evaluate_dataset(truth, load_predictions(PREDICTIONS))

def test_item_counts():
    summary = _summary()
    assert summary["receipts"] == 2
    assert summary["items"] == {"true_positives": 4, "predicted": 5, "truth": 5}

def test_field_counts():
    assert _summary()["fields"] == {
        "truth": 5, "name_matched": 5, "quantity_correct": 5, "price_correct": 4,
    }

def test_validation_tamper_and_flag_counts():
    summary = _summary()
    assert summary["validation_pass"] == {"receipts": 1, "passed": 1}
    assert summary["tamper"] == {"tested": 3, "detected": 3}
    assert summary["error_flagged"] == {"receipts": 1, "flagged": 1}

def test_errors_are_listed():
    errors = _summary()["errors"]
    assert [e["receipt_id"] for e in errors] == ["SAMPLE002"]
    assert len(errors[0]["extra"]) == 1 and len(errors[0]["missed"]) == 1

def test_missing_prediction_counts_as_missed():
    truth = {"R1": [{"name": "COLA", "quantity": 1, "line_total": 260}]}
    summary = evaluate_dataset(truth, {})
    assert summary["missing_predictions"] == ["R1"]
    assert summary["items"] == {"true_positives": 0, "predicted": 0, "truth": 1}

def test_report_text_contains_fractions():
    text = format_report(_summary())
    assert "4/5 = 80.0%" in text
    assert "1/1 = 100.0%" in text
    assert "3/3 = 100.0%" in text
    assert "SAMPLE002" in text

def test_empty_dataset_does_not_crash():
    text = format_report(evaluate_dataset({}, {}))
    assert "n/a" in text

def test_cli_writes_output_file(tmp_path):
    out = tmp_path / "report.md"
    code = main(["--truth", str(TRUTH), "--predictions", str(PREDICTIONS), "-o", str(out)])
    assert code == 0
    assert "Item precision" in out.read_text(encoding="utf-8")