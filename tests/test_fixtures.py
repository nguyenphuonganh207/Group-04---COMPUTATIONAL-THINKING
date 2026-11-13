import json
from pathlib import Path

from item_parser import run

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name):
    with open(FIXTURES / name, encoding="utf-8") as f:
        return json.load(f)


def test_sample_receipt_matches_expected_output():
    data = _load("sample_input.json")
    expected = _load("sample_expected_output.json")
    assert run(data["lines"], data["total_candidates"]) == expected