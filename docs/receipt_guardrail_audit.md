# Receipt Guardrail Integration Report

## Scope and W03 status

W01/W02 are integrated from pushed commit `f257eb1` on `feature/nguyen-guardrail`. The current `feature/han-frontend-web` worktree contains the Guardrail source, tests, Dev/Test inputs, OCR box-text inputs, and result artifacts.

I found no official W03 assignment, work plan, acceptance criteria, or integration contract in project docs or Git history. The integration below follows the explicit user-requested API/UI workflow; it does not establish that the course's formal W03 checklist is 100% complete.

## Implemented flow

`existing OCR box-text or plain TXT/CSV -> upload API -> OCR row normalization -> field extraction -> Guardrail -> review result in frontend`

- FastAPI now mounts `/api/receipts/parse` alongside existing receipt routes.
- OCR box rows are parsed into text and bounding boxes before Guardrail scoring; plain TXT remains supported.
- OCR charset/row issues and missing TOTAL are surfaced for review. OCR-box extraction no longer guesses the largest numeric token as a receipt total.
- Response adds `guardrail_results` without removing existing `receipts` or `errors` fields. CSV is parsed and marked `NOT_RUN` because the OCR guardrail does not apply to structured CSV.
- Frontend multipart upload sends the existing auth token, routes to a review page, and displays accepted/rejected/needs-review status, score, reasons, extracted fields, and parse issues.
- `scripts/receipt_api_batch_check.py` sends every available OCR text file through the actual FastAPI upload/extraction/Guardrail endpoint and records one result row per receipt.

## Automated results

| Check | Result |
|---|---:|
| Guardrail unit + batch tests | 20 passed |
| Backend tests | 14 passed |
| Curated negative samples | 8/8 rejected correctly |
| Dev split | 120 IDs, no duplicates |
| Test split | 80 IDs, no duplicates |
| Dev/Test overlap | 0 IDs |
| Frontend production build | Passed |

### Dev/Test at threshold 5

| Split | Accepted | Recall | Mean checker time | P95 checker time |
|---|---:|---:|---:|---:|
| Dev | 110/120 | 91.67% | 0.2966 ms | 0.5420 ms |
| Test | 74/80 | 92.50% | 0.2929 ms | 0.5180 ms |

All threshold rows are in `output/guardrail_dev_threshold_comparison.csv` and `output/guardrail_test_threshold_comparison.csv`; the scripts no longer overwrite each other's threshold table. Per-receipt Dev/Test CSVs now serialize the checker's `reasons` and use LF line endings.

### OCR-box checker batch

The standalone checker processed all 973 `raw/box/*.txt` inputs: 839 accepted, 133 rejected, 1 needs review, 0 processing errors. Mean parse-plus-checker time was 0.4498 ms; P95 was 0.8283 ms. This measures existing OCR text, not image OCR.

### Upload API batch

The final run sent all 973 files individually through `/api/receipts/parse`:

| Outcome | Count |
|---|---:|
| HTTP 200 | 973 |
| At least one extracted receipt | 367 |
| Guardrail accepted | 51 |
| Guardrail rejected | 43 |
| Needs manual review | 879 |
| Processing errors | 0 |
| Rows with parse issues | 606 |
| Rows with extraction warnings | 316 |

Mean per-file API time was 1.9473 ms; P95 was 3.5515 ms after the remote receipt router was merged. The high review count is intentional: missing/uncertain extraction is not treated as a confident acceptance. Results, including each receipt ID, extracted values, Guardrail result, reasons, parse issues, and runtime, are in `output/receipt_api_batch_results.csv`.

TestClient checks against the merged categorization router also returned HTTP 200 for `/api/receipts/samples`, `/api/receipts/workspace`, and `/api/receipts/analyze`.

## Full categorization pipeline batch

The final batch called the merged `/api/receipts/analyze` endpoint once for each of the 973 OCR box-text receipts. This exercises the available semantic splitter, Guardrail, extraction, arithmetic/validation, and categorization pipeline (but still does not run OCR on original images).

| Outcome | Count |
|---|---:|
| API responses successful | 973/973 |
| Extraction returned fields/items | 908 |
| Guardrail accepted | 908 |
| Guardrail rejected | 65 |
| Pipeline accepted | 145 |
| Pipeline rejected | 64 |
| Needs manual review | 764 |
| Rows with validation/warnings | 662 |
| Processing errors | 0 |

Mean per-file pipeline time was 3.8830 ms; P95 was 6.4009 ms. The full response record, Guardrail details, extraction fields, warnings, and processing time for each ID are in `output/full_pipeline_batch_results.csv`. `NEEDS_REVIEW` is broader than Guardrail acceptance: it includes receipts with downstream validation warnings. The categorization LLM fallback is disabled unless explicitly enabled with both `SMART_RECEIPT_LLM` and `OPENAI_API_KEY`; this evaluation did not enable it.

## Browser check

Backend and Vite were started locally. After demo login, I uploaded real dataset files through the UI and verified the review page:

- `X51005433492.txt`: Accepted, 8/8, extracted merchant/date/total displayed.
- `X51005230616.txt`: Rejected, 8/8, item-line rejection reason displayed.
- `X00016469612.txt`: Needs review; no extracted total is fabricated, and “Could not find a TOTAL line” appears as a processing issue.

The review page states that these results are not saved to the workspace. Persisting reviewed receipts is not implemented by this integration. React Router emitted its standard v7 future-flag warnings; the upload/review interaction completed.

## Fixes and remaining limits

- Fixed Dev/Test threshold output collision and incorrect singular `reason` lookup; the checker returns `reasons`.
- Added encoding fallback and per-line OCR error reporting to the direct batch checker.
- Fixed backend parser module imports and mounted the upload route; added missing multipart and `httpx2` development dependencies.
- Fixed Guardrail response propagation, frontend multipart handling, missing upload/review routes, and the incorrect Add Receipt URL.
- Disabled largest-number total inference for OCR-box inputs to prevent false extracted totals.
- The repo still has no official W03 requirements document, so formal W03 completion cannot be certified.
- The categorization router's required `src/` packages were restored from existing team refs: the pipeline/splitter/parser packages from `tam-ghep`, and the learning-enabled categorizer from `origin/feature/thu-categorizer`. No files outside the router's direct import requirements were included.
- `raw/box` contains OCR text/bboxes, not original receipt images. Image OCR was not run.
- The OCR extractor is conservative and often flags warnings or parse issues; 879/973 API results require review. The current review flow does not persist data.
- The direct checker batch result and upload-API batch result are different evaluations and must not be conflated.

## Run

From the repository root:

```sh
PYTHONPATH=src python -m pytest -q tests/test_guardrail.py tests/test_guardrail_batch.py
PYTHONPATH=src python tests/run_negative_samples.py
PYTHONPATH=src python scripts/guardrail_dev_check.py
PYTHONPATH=src python scripts/guardrail_test_check.py
PYTHONPATH=src python scripts/guardrail_batch_check.py
PYTHONPATH=src python -m pytest -q backend/tests
PYTHONPATH=src python scripts/receipt_api_batch_check.py
PYTHONPATH=.:src python scripts/full_pipeline_batch_check.py
```

Start the application with `PYTHONPATH=src DEMO_MODE=true uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000`; in another terminal run `cd frontend && npm run dev -- --host 127.0.0.1 --port 5173`.