# W02 - Receipt Guardrail Evaluation

- Dev receipts: 240
- Curated negative samples: 8
- Default threshold: 5

## Dev threshold comparison

| Threshold | Accepted | Rejected | Recall | Mean ms | P95 ms |
|---:|---:|---:|---:|---:|---:|
| 3 | 206 | 34 | 85.83% | 0.4357 | 1.0695 |
| 4 | 206 | 34 | 85.83% | 0.3318 | 0.6987 |
| 5 | 206 | 34 | 85.83% | 0.2922 | 0.4381 |
| 6 | 206 | 34 | 85.83% | 0.2839 | 0.412 |
| 7 | 204 | 36 | 85.0% | 0.2832 | 0.4077 |
| 8 | 190 | 50 | 79.17% | 0.2838 | 0.4358 |

## Negative sample rejection

| Threshold | Correctly rejected | Total | Rejection rate |
|---:|---:|---:|---:|
| 3 | 8 | 8 | 100.0% |
| 4 | 8 | 8 | 100.0% |
| 5 | 8 | 8 | 100.0% |
| 6 | 8 | 8 | 100.0% |
| 7 | 8 | 8 | 100.0% |
| 8 | 8 | 8 | 100.0% |

## Interpretation and limitations

- Dev contains valid receipts only; use it to measure recall and false rejection.
- Negative samples are curated examples, not a representative production sample.
- Do not combine the two datasets to claim overall accuracy.
- Runtime is measured for the Guardrail checker only, not the complete OCR pipeline.
- OCR lines without a semantic region are treated as BODY, following the checker's default.
- Threshold selection should consider both Dev recall and negative rejection.
