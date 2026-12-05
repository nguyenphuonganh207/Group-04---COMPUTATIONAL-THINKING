import json
from pathlib import Path

import pytest

from src.pipeline.pipeline import Pipeline, main, run_directory
from src.schema.schema import sample_record, validate_record

DATA = Path(__file__).resolve().parent.parent / "data"


def test_sample_record_is_valid():
    assert validate_record(sample_record()) == []


def test_end_to_end_with_all_stubs(monkeypatch):
    import importlib
    monkeypatch.setattr(importlib, "import_module", lambda name: (_ for _ in ()).throw(ModuleNotFoundError(name=name)))
    p = Pipeline()
    rec = p.process_file(DATA / "sample_receipt.txt")
    assert validate_record(rec) == []
    assert rec["receipt_id"] == "sample_receipt"
    assert rec["store"] == "F&P PHARMACY"
    assert rec["date_ambiguous"] is True
    assert rec["validation"]["status"] == "OK"
    assert len(rec["items"]) == 3
    assert any("ambiguous" in w for w in rec["validation"]["warnings"])
    assert p.stubs_used == {"splitter", "guardrail", "header_footer",
                            "item_parser", "categorizer", "arithmetic"}


def test_malformed_lines_flow_into_validation_warnings():
    rec = Pipeline().process_file(DATA / "sample_malformed.txt")
    w = rec["validation"]["warnings"]
    assert any(x.startswith("Line 2 skipped") for x in w)
    assert any(x.startswith("Line 3 skipped") for x in w)


def test_guardrail_rejection_bypasses_extraction():
    called = []

    def reject(lines):
        return {"is_receipt": False, "score": 3, "reasons": ["no item lines"]}

    def spy(*a):
        called.append(a)
        return {}

    p = Pipeline(overrides={"guardrail": reject, "header_footer": spy,
                            "item_parser": spy, "arithmetic": spy})
    rec = p.process_file(DATA / "sample_receipt.txt")
    assert called == []
    assert rec["validation"]["status"] == "REJECTED"
    assert rec["store"] is None and rec["date"] is None
    assert rec["items"] == [] and rec["totals"]["extracted_total"] is None
    assert rec["guardrail"] == {"is_receipt": False, "score": 3, "reasons": ["no item lines"]}
    assert validate_record(rec) == []


def test_empty_file_is_rejected(tmp_path):
    f = tmp_path / "EMPTY.txt"
    f.write_text("garbage\n")
    rec = Pipeline().process_file(f)
    assert rec["validation"]["status"] == "REJECTED"
    assert validate_record(rec) == []


def test_real_module_replaces_stub():
    def my_parser(body):
        return [{"name": "MILK", "quantity": 2, "unit_price": 300}]

    p = Pipeline(overrides={"item_parser": my_parser})
    rec = p.process_file(DATA / "sample_receipt.txt")
    assert rec["items"][0]["name"] == "MILK"
    assert rec["items"][0]["line_total"] == 600  # được suy ra từ quantity * unit_price
    assert "item_parser" not in p.stubs_used  # bản thật thì không tính là stub


def test_line_total_only_item_not_multiplied_twice():
    p = Pipeline(overrides={"item_parser": lambda b: [{"name": "X", "quantity": 3, "line_total": 900}]})
    item = p.process_file(DATA / "sample_receipt.txt")["items"][0]
    assert item["unit_price"] == 300 and item["line_total"] == 900


def test_failing_module_falls_back_with_warning():
    def boom(lines):
        raise RuntimeError("bug")

    p = Pipeline(overrides={"header_footer": boom})
    rec = p.process_file(DATA / "sample_receipt.txt")
    assert any("header_footer failed" in w for w in rec["validation"]["warnings"])
    assert rec["store"] == "F&P PHARMACY"


def test_strict_mode_raises_on_missing_module(monkeypatch):
    import importlib
    monkeypatch.setattr(importlib, "import_module", lambda name: (_ for _ in ()).throw(ModuleNotFoundError(name=name)))
    with pytest.raises(ModuleNotFoundError):
        Pipeline(strict=True).process_file(DATA / "sample_receipt.txt")


def test_bad_arithmetic_status_becomes_needs_review():
    p = Pipeline(overrides={"arithmetic": lambda i, t: {"calculated_total": 1, "status": "???"}})
    rec = p.process_file(DATA / "sample_receipt.txt")
    assert rec["validation"]["status"] == "NEEDS_REVIEW"
    assert validate_record(rec) == []


def test_cli_single_file_and_directory(tmp_path, capsys):
    assert main([str(DATA / "sample_receipt.txt"), "-o", str(tmp_path / "r.json")]) == 0
    assert validate_record(json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))) == []

    summary = run_directory(DATA, tmp_path / "out")
    assert sum(summary.values()) == 2
    assert (tmp_path / "out" / "sample_receipt.json").exists()


def test_cli_missing_input(capsys):
    assert main(["no_such_file.txt"]) == 1


def test_validate_record_catches_errors():
    bad = sample_record()
    bad["items"][0]["unit_price"] = 12.5
    bad["store"] = ""
    errs = validate_record(bad)
    assert any("unit_price" in e for e in errs) and any("store" in e for e in errs)

    rej = sample_record()
    rej["validation"]["status"] = "REJECTED"
    assert validate_record(rej)  # is_receipt=True nhưng REJECTED, còn items/store