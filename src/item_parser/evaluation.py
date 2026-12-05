"""Item-level evaluation (W2-06): precision, recall and F1 of parsed items."""
from collections import Counter
from .checker import check_totals, line_amount

def normalize_name(name) -> str:
    """Upper-case the name and ignore whitespace differences."""
    return "".join((name or "").upper().split())

def item_key(item: dict) -> tuple:
    """An item counts as correct only if name, quantity and amount all match."""
    return (
        normalize_name(item.get("name")),
        item.get("quantity", 1),
        line_amount(item),
    )

def _ratio(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0

def evaluate_items(predicted: list, truth: list) -> dict:
    """Compare predicted items with ground-truth items of one receipt.

    Items are compared as a multiset, so order does not matter and duplicate
    items are matched one by one. A wrong price counts as one extra item
    (predicted but not real) and one missed item (real but not predicted).
    """
    predicted_keys = Counter(item_key(i) for i in predicted)
    truth_keys = Counter(item_key(i) for i in truth)

    matched = predicted_keys & truth_keys
    true_positives = sum(matched.values())

    if not predicted and not truth:
        precision = recall = f1 = 1.0  # nothing to find and nothing found
    else:
        precision = _ratio(true_positives, len(predicted))
        recall = _ratio(true_positives, len(truth))
        f1 = _ratio(2 * precision * recall, precision + recall)

    return {
        "true_positives": true_positives,
        "predicted": len(predicted),
        "truth": len(truth),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "extra": list((predicted_keys - matched).elements()),
        "missed": list((truth_keys - matched).elements()),
    }

def evaluate_fields(predicted: list, truth: list) -> dict:
    """Count correct fields (name, quantity, price) for one receipt.

    Each truth item is first matched with an identical predicted item, so
    duplicate names are not mixed up. The remaining truth items are matched by
    name only, and then their quantity and amount are compared.
    Returns counts (not ratios) so they can be summed across receipts.
    """
    unused = list(predicted)
    counts = {
        "truth": len(truth),
        "name_matched": 0,
        "quantity_correct": 0,
        "price_correct": 0,
    }

    leftover = []
    for t in truth:
        index = next(
            (i for i, p in enumerate(unused) if item_key(p) == item_key(t)), None
        )
        if index is None:
            leftover.append(t)
            continue
        unused.pop(index)
        counts["name_matched"] += 1
        counts["quantity_correct"] += 1
        counts["price_correct"] += 1

    for t in leftover:
        name = normalize_name(t.get("name"))
        index = next(
            (i for i, p in enumerate(unused) if normalize_name(p.get("name")) == name),
            None,
        )
        if index is None:
            continue  # the item was not found by name
        match = unused.pop(index)
        counts["name_matched"] += 1
        if match.get("quantity", 1) == t.get("quantity", 1):
            counts["quantity_correct"] += 1
        if line_amount(match) == line_amount(t):
            counts["price_correct"] += 1

    return counts

def field_accuracies(counts: dict) -> dict:
    """Turn (summed) counts into name, quantity and price accuracy.

    Quantity and price accuracy are measured over the items whose name was found.
    """
    return {
        "name": _ratio(counts["name_matched"], counts["truth"]),
        "quantity": _ratio(counts["quantity_correct"], counts["name_matched"]),
        "price": _ratio(counts["price_correct"], counts["name_matched"]),
    }

def validation_pass_counts(results: list) -> dict:
    """Count how many known-correct receipts pass the arithmetic check.

    results: run() outputs of receipts whose items are known to be correct.
    A receipt that does not pass is a false alarm.
    """
    passed = sum(1 for r in results if r["validation"]["status"] == "OK")
    return {"receipts": len(results), "passed": passed}

def tamper_detection(
    items: list,
    tax: int,
    discount: int,
    rounding: int,
    total_candidates: list,
    delta: int = 100,
) -> dict:
    """Raise the price of each item by delta and count how often it is flagged.

    Only receipts that pass the check unchanged are used. A change smaller than
    or equal to the tolerance cannot be detected, so delta should be larger than
    the printed rounding. Returns counts so they can be summed across receipts.
    """
    baseline = check_totals(items, tax, discount, rounding, total_candidates)
    if baseline["status"] != "OK":
        return {"tested": 0, "detected": 0}

    detected = 0
    for index in range(len(items)):
        changed = [dict(item) for item in items]
        changed[index]["line_total"] = line_amount(items[index]) + delta
        result = check_totals(changed, tax, discount, rounding, total_candidates)
        if result["status"] != "OK":
            detected += 1
    return {"tested": len(items), "detected": detected}