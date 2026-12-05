import pytest
from item_parser.evaluation import (
    evaluate_fields,
    evaluate_items,
    field_accuracies,
    tamper_detection,
    validation_pass_counts,
)

def _it(name, quantity, line_total):
    return {"name": name, "quantity": quantity,
            "unit_price": None, "line_total": line_total}

COLA = _it("COLA", 1, 260)
MILK = _it("MILK", 1, 650)
BREAD = _it("BREAD", 2, 500)

def test_perfect_match():
    result = evaluate_items([COLA, MILK], [COLA, MILK])
    assert result["precision"] == 1.0
    assert result["recall"] == 1.0
    assert result["f1"] == 1.0
    assert result["extra"] == [] and result["missed"] == []

def test_missed_item_lowers_recall():
    result = evaluate_items([COLA, MILK], [COLA, MILK, BREAD])
    assert result["precision"] == 1.0
    assert result["recall"] == pytest.approx(2 / 3)
    assert result["f1"] == pytest.approx(0.8)
    assert len(result["missed"]) == 1

def test_extra_item_lowers_precision():
    result = evaluate_items([COLA, MILK, BREAD], [COLA, MILK])
    assert result["precision"] == pytest.approx(2 / 3)
    assert result["recall"] == 1.0
    assert len(result["extra"]) == 1

def test_wrong_price_is_extra_and_missed():
    result = evaluate_items([_it("COLA", 1, 260)], [_it("COLA", 1, 270)])
    assert result["true_positives"] == 0
    assert result["f1"] == 0.0
    assert len(result["extra"]) == 1 and len(result["missed"]) == 1

def test_name_ignores_case_and_extra_spaces():
    result = evaluate_items([_it("cola  ", 1, 260)], [COLA])
    assert result["f1"] == 1.0

def test_name_ignores_spaces_between_words():
    predicted = [_it("Athletic Shoe", 1, 5500)]
    truth = [_it("AthleticShoe", 1, 5500)]

    assert evaluate_items(predicted, truth)["f1"] == 1.0
    assert evaluate_fields(predicted, truth)["name_matched"] == 1

def test_name_normalization_does_not_ignore_punctuation():
    result = evaluate_items(
        [_it("B-PREMIUM RUM", 1, 1000)],
        [_it("B PREMIUM RUM", 1, 1000)],
    )

    assert result["f1"] == 0.0

def test_both_empty_is_perfect():
    assert evaluate_items([], [])["f1"] == 1.0

def test_nothing_predicted_scores_zero():
    result = evaluate_items([], [COLA])
    assert result["precision"] == 0.0 and result["recall"] == 0.0

def test_order_does_not_matter():
    result = evaluate_items([MILK, COLA], [COLA, MILK])
    assert result["f1"] == 1.0

def test_duplicate_items_are_matched_one_by_one():
    result = evaluate_items([COLA], [COLA, COLA])
    assert result["true_positives"] == 1
    assert result["precision"] == 1.0
    assert result["recall"] == 0.5

def test_truth_with_unit_price_only():
    truth = [{"name": "COLA", "quantity": 2, "unit_price": 260, "line_total": None}]
    result = evaluate_items([_it("COLA", 2, 520)], truth)
    assert result["f1"] == 1.0

def test_fields_perfect():
    counts = evaluate_fields([COLA, MILK], [COLA, MILK])
    assert counts == {"truth": 2, "name_matched": 2,
                      "quantity_correct": 2, "price_correct": 2}

def test_fields_wrong_price():
    counts = evaluate_fields([_it("COLA", 1, 260)], [_it("COLA", 1, 270)])
    assert counts == {"truth": 1, "name_matched": 1,
                      "quantity_correct": 1, "price_correct": 0}

def test_fields_wrong_quantity():
    counts = evaluate_fields([_it("BREAD", 1, 500)], [_it("BREAD", 2, 500)])
    assert counts["quantity_correct"] == 0
    assert counts["price_correct"] == 1

def test_fields_missing_item():
    counts = evaluate_fields([], [COLA])
    assert counts == {"truth": 1, "name_matched": 0,
                      "quantity_correct": 0, "price_correct": 0}

def test_fields_misspelled_name_is_not_matched():
    counts = evaluate_fields([_it("C0LA", 1, 260)], [COLA])
    assert counts["name_matched"] == 0

def test_fields_duplicate_names_matched_exactly_first():
    truth = [_it("COLA", 1, 260), _it("COLA", 1, 270)]
    predicted = [_it("COLA", 1, 270), _it("COLA", 1, 260)]
    assert evaluate_fields(predicted, truth)["price_correct"] == 2

def test_field_accuracies():
    counts = {"truth": 4, "name_matched": 3,
              "quantity_correct": 3, "price_correct": 2}
    acc = field_accuracies(counts)
    assert acc["name"] == 0.75
    assert acc["quantity"] == 1.0
    assert acc["price"] == pytest.approx(2 / 3)

def test_field_accuracies_empty_does_not_divide_by_zero():
    counts = {"truth": 0, "name_matched": 0,
              "quantity_correct": 0, "price_correct": 0}
    assert field_accuracies(counts) == {"name": 0.0, "quantity": 0.0, "price": 0.0}

def test_tamper_is_detected_for_every_item():
    items = [_it("A", 1, 1000), _it("B", 1, 500)]
    result = tamper_detection(items, 0, 0, 0, [1500])
    assert result == {"tested": 2, "detected": 2}

def test_tamper_skips_receipt_that_does_not_pass():
    items = [_it("A", 1, 1000)]
    result = tamper_detection(items, 0, 0, 0, [9999])
    assert result == {"tested": 0, "detected": 0}

def test_tamper_within_tolerance_is_not_detected():
    items = [_it("A", 1, 1000)]
    result = tamper_detection(items, 0, 0, 5, [1000], delta=3)
    assert result == {"tested": 1, "detected": 0}

def test_tamper_with_tax_and_discount():
    items = [_it("A", 1, 1000)]
    result = tamper_detection(items, 60, 100, 0, [960])
    assert result == {"tested": 1, "detected": 1}

def test_tamper_with_no_items():
    assert tamper_detection([], 0, 0, 0, [1000]) == {"tested": 0, "detected": 0}

def test_validation_pass_counts():
    good = {"validation": {"status": "OK"}}
    bad = {"validation": {"status": "NEEDS_REVIEW"}}
    assert validation_pass_counts([good, good, bad]) == {"receipts": 3, "passed": 2}

def test_validation_pass_counts_empty():
    assert validation_pass_counts([]) == {"receipts": 0, "passed": 0}

def test_tamper_still_detected_when_prices_include_tax():
    items = [_it("A", 1, 1000), _it("B", 1, 500)]
    assert tamper_detection(items, 90, 0, 0, [1500]) == {"tested": 2, "detected": 2}