# item_parser (W1-05 and W1-06)

Parses item lines from the BODY zone and checks that the items add up to the
total printed on the receipt. Owner: Hà.

## Entry point

```python
from item_parser import run

result = run(lines, total_candidates)
```

**Input**

- `lines`: list of line dicts `{"line_index", "region", "text", "boxes"}`
  (BODY and FOOTER lines, as produced by the semantic splitter).
- `total_candidates`: list of candidate totals as integers (smallest currency
  unit), best candidate first.

**Output** (follows the shared receipt schema)

```python
{
  "items": [{"name", "quantity", "unit_price", "line_total"}],
  "totals": {"subtotal", "tax", "discount", "rounding",
             "extracted_total", "total_candidates", "calculated_total"},
  "validation": {"status", "warnings"},
}
```

`category`, `confidence` and `needs_review` of each item are added later by the
categorization module, not here.

## Conventions

- **Money** is an integer in the smallest unit (`2.60` is stored as `260`).
- **One price per line.** OCR usually gives only one price per item line. That
  price is stored in `line_total` and `unit_price` is `None` (`null` in JSON).
  The arithmetic check then uses `line_total` as is and never multiplies it by
  `quantity` again. If `unit_price` is present, the amount is
  `quantity * unit_price`.
- **Quantity** defaults to 1. A leading `N x` (for example `2 x COLA 5.20`)
  sets it.
- **Skipped lines.** Lines about GST, tax, VAT, SST, discount, rounding, cash or
  change are not items. Their amounts are collected by `parse_adjustments`.
- **Discount** is stored as a positive number. **Rounding** keeps its sign.
  Missing tax, discount and rounding default to `0`.
- **Missing values** are `None` (never `""`), except tax, discount and rounding.

## Arithmetic check

Two formulas are tried for each total candidate, in this order:

1. `calculated_total = sum(item amounts) + tax - discount`
2. `calculated_total = sum(item amounts) - discount`, used when the item prices
   already include the tax (common with GST-inclusive prices). A warning
   `Prices appear to include tax (tax was not added)` is added.

- Each total candidate is tried in order. The first one within tolerance becomes
  `extracted_total` and the status is `OK`. `calculated_total` is the value of the
  formula that matched.
- If none matches (or there are no items or no candidates), the status is
  `NEEDS_REVIEW` and `calculated_total` is the value of formula 1.
- **Tolerance** = `max(abs(rounding), BASE_TOLERANCE)`. `BASE_TOLERANCE` is a
  named parameter in `checker.py` (currently `0`). It will be tuned on the dev
  set in week 2.

## Error handling

`run` never raises on bad input. A line that is not a dict is skipped and a
message is added to `validation.warnings`.

## Known limitations

- Accepting two formulas makes the check a little less strict: a mistake that
  happens to be exactly the tax amount would not be detected.
- If the same tax amount is printed twice (for example in a tax summary), it is
  counted twice.
- Lines with two prices (unit price and line total) are not handled yet.
- `subtotal` is not extracted by this module (always `None`).

## Tests

```
python -m pytest
```

Sample data: `tests/fixtures/sample_input.json` and
`tests/fixtures/sample_expected_output.json`.