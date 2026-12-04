# Receipt Guardrail Evaluation

## Current Nguyen Split (120 Dev / 80 Test)

The current Nguyen split is defined in `data/splits/receipt_splits_nguyen.json`. `scripts/guardrail_dev_check.py` and `scripts/guardrail_test_check.py` validate this file with `src/guardrail/splits.py` before evaluation. The validator checks 120 Dev IDs, 80 Test IDs, duplicates, overlap, OCR-file availability, and Ground Truth coverage.

Threshold 5 remains the configured default. Results below are from the latest run on this split:

| Split | Accepted | Rejected | Recall | False rejection | Mean ms | P95 ms |
|---|---:|---:|---:|---:|---:|---:|
| Nguyen Dev | 110/120 | 10/120 | 91.67% | 8.33% | 0.2826 | 0.4480 |
| Nguyen Test | 74/80 | 6/80 | 92.50% | 7.50% | 0.2944 | 0.5212 |

The threshold sweep is saved separately in `output/guardrail_dev_threshold_comparison.csv` and `output/guardrail_test_threshold_comparison.csv`; per-receipt decisions and `reasons` are in `output/guardrail_dev_results.csv` and `output/guardrail_test_results.csv`.

## Legacy W02 Benchmark (240 Dev)

`scripts/evaluate_guardrail_w02.py` uses `data/splits/receipt_splits.json`, a distinct 240-receipt Dev cohort. It must not be mixed with or used to overwrite the Nguyen 120/80 split artifacts. Its latest run produced:

| Threshold | Accepted | Rejected | Recall | False rejection | Mean ms | P95 ms |
|---:|---:|---:|---:|---:|---:|---:|
| 3 | 206/240 | 34/240 | 85.83% | 14.17% | 0.2901 | 0.4505 |
| 4 | 206/240 | 34/240 | 85.83% | 14.17% | 0.2872 | 0.4558 |
| 5 | 206/240 | 34/240 | 85.83% | 14.17% | 0.2886 | 0.4604 |
| 6 | 206/240 | 34/240 | 85.83% | 14.17% | 0.2888 | 0.4445 |
| 7 | 204/240 | 36/240 | 85.00% | 15.00% | 0.2860 | 0.4509 |
| 8 | 190/240 | 50/240 | 79.17% | 20.83% | 0.4930 | 1.3825 |

The legacy evaluator now writes only `guardrail_legacy_*` artifacts, avoiding collisions with the Nguyen split outputs. Its latest threshold-5 result is 206/240 accepted (85.83% recall, 14.17% false rejection). Earlier committed `guardrail_metrics.json` and unprefixed 240-Dev result/report files are preserved as historical outputs and were not rewritten.

## Curated Negative Samples

The standalone negative runner rejected 8/8 curated negative samples at threshold 5 (100% on this curated set). This is not a production specificity or precision estimate.

Precision is not reported: the Dev/Test splits contain positive receipts, while the eight negative examples are a small curated set, not a representative or jointly sampled labeled evaluation set. Do not combine these cohorts to claim overall accuracy. The split Ground Truth provides receipt field labels, not positive/negative document labels. Threshold 5 remains the configured default; the sweep shows recall/rejection trade-offs but does not establish a statistically optimal threshold.

## Full OCR-Box Batch

The latest `scripts/guardrail_batch_check.py` run processed 973/973 files from `raw/box`: 839 accepted, 133 rejected, 1 needs review due to an OCR encoding fallback, and 0 processing errors. Mean parse-plus-checker time was 0.4249 ms; P95 was 0.7000 ms. This uses existing OCR text and bounding boxes; no image OCR was run. Per-receipt details are in `output/guardrail_batch_results.csv`.

Latest automated test runs: 21 Guardrail tests passed (including split completeness/no-leakage), and 6 backend tests passed. The Nguyen branch has no upload/parser modules; these backend tests do not represent FastAPI upload integration tests.

## Scope and Limitations

- The checker receives OCR text/boxes; its timing excludes image OCR and the complete application pipeline.
- Missing semantic regions default to BODY in the checker evaluation input.
- This branch has the standalone Guardrail, splits, negative samples and evaluation scripts, but no FastAPI upload/parser integration modules. The integrated API/UI tests and run belong to `feature/han-frontend-web`, not this branch.
- Formal W03 acceptance requirements are not present in the repository, so formal W03 completion cannot be certified from project documentation.

## Reproduction

From the repository root:

```sh
PYTHONPATH=src python -m pytest -q tests/test_guardrail.py tests/test_guardrail_batch.py
PYTHONPATH=src python tests/run_negative_samples.py
PYTHONPATH=src python scripts/guardrail_dev_check.py
PYTHONPATH=src python scripts/guardrail_test_check.py
PYTHONPATH=src python scripts/guardrail_batch_check.py
PYTHONPATH=src python scripts/evaluate_guardrail_w02.py
```
