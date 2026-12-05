import copy
import json
from pathlib import Path
import pytest
from item_parser import run

FIXTURES = Path(__file__).parent / "fixtures"

def _load(name):
    with open(FIXTURES / name, encoding="utf-8") as f:
        return json.load(f)

def test_sample_receipt_matches_expected_output():
    data = _load("sample_input.json")
    expected = _load("sample_expected_output.json")
    assert run(data["lines"], data["total_candidates"]) == expected

@pytest.mark.parametrize(
    "index,new_text",
    [
        (2, "2 x PANADOL ACTIFAST 10S 26.00"),  # was 25.00
        (3, "MINERAL WATER 500ML 3.60"),         # was 2.60
        (4, "MYSTERY ITEM XYZ 6.00"),            # was 5.00
    ],
)

def test_tampered_price_is_detected(index, new_text):
    """Raising any one price by 1.00 must make the receipt NEEDS_REVIEW."""
    data = _load("sample_input.json")
    lines = copy.deepcopy(data["lines"])
    lines[index]["text"] = new_text

    result = run(lines, data["total_candidates"])

    assert result["validation"]["status"] == "NEEDS_REVIEW"
    assert result["totals"]["calculated_total"] == 3360  # 32.60 + 1.00