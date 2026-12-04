# Group-04---COMPUTATIONAL-THINKING

This repository is Group 04's Project for Computational Thinking Course in Semester 1, 2026-2027.

## Receipt Guardrail (Nguyen - W01/W02/W03)

The Receipt Guardrail is a standalone evidence-scoring checker that determines whether an OCR-extracted document is a genuine retail receipt. It scores evidence (TOTAL amount, date, right-aligned price lines, tax keywords) and rejects statements, invoices without items, and non-receipt documents.

### What it does
- Scores each receipt on evidence strength (max 8 points)
- Accepts when score >= 5, has >= 1 item line, has TOTAL + amount, and is not a statement
- Returns `{"is_receipt": bool, "score": int, "reasons": list[str]}`
- This branch provides the standalone OCR-box Guardrail and evaluation tools. The FastAPI upload/parser integration is maintained on `feature/han-frontend-web`, not in this branch.

### Source files
- `src/guardrail/checker.py` — core evidence-scoring checker
- `src/guardrail/__init__.py` — package init
- `tests/test_guardrail.py` — unit tests
- `tests/test_guardrail_batch.py` — batch OCR parser tests
- `tests/run_negative_samples.py` — negative sample evaluation
- `scripts/guardrail_dev_check.py` — Dev split evaluation (thresholds 3-8)
- `scripts/guardrail_test_check.py` — Test split evaluation (thresholds 3-8)
- `scripts/guardrail_batch_check.py` — full OCR-box batch audit
- `scripts/prepare_data.py` — data preparation for evaluation
- `data/splits/receipt_splits_nguyen.json` — 120 Dev / 80 Test split
- `data/splits/ground_truth.json` — ground truth for Dev receipts
- `data/negative_samples/` — 8 curated negative samples
- `docs/receipt_guardrail_audit.md` — detailed integration report

### How to run
From the repository root, set `PYTHONPATH=src`:

```sh
# Unit tests + batch tests
PYTHONPATH=src python -m pytest -q tests/test_guardrail.py tests/test_guardrail_batch.py

# Negative sample evaluation (all 8 must be rejected)
PYTHONPATH=src python tests/run_negative_samples.py

# Dev/Test threshold evaluation (writes to separate CSV files)
PYTHONPATH=src python scripts/guardrail_dev_check.py
PYTHONPATH=src python scripts/guardrail_test_check.py

# Full OCR-box batch audit (all raw/box/*.txt files)
PYTHONPATH=src python scripts/guardrail_batch_check.py

# Backend tests
PYTHONPATH=src python -m pytest -q backend/tests
```

### W01–W03 status
- **W01** (standalone evidence-scoring checker): Complete — `src/guardrail/checker.py`
- **W02** (Dev/Test evaluation on curated split): Complete — 120 Dev / 80 Test, threshold 5 default
- **W03**: Formal assignment/acceptance criteria are not present in this repository. This branch validates the standalone OCR-box workflow; API/UI integration lives on `feature/han-frontend-web` and is not part of this branch's source tree.
