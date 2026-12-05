# Milestone 1 - Receipt Guardrail Evaluation (200 Test receipts + 35 Negative samples)

## 1. Dataset statistics

- Ground Truth source: `origin/data:hand_labelled_test_200.csv` - 200 unique receipt IDs (5009 labelled lines).
- SROIE OCR (80): local worktree `raw/box/`, all 80 matched; missing: 0.
- WildReceipt OCR (120): `origin/feature/phuonganh-loader-normalizer:TEST_SET/` (Phuong Anh's branch), all 120 matched by receipt ID; missing: 0.
- Total genuine receipts evaluated: 200 (0 duplicates in GT; no ID guessing used).
- Negative samples: 8 Dev (W2) + 27 Held-out (10 Easy / 10 Medium / 7 Hard Adversarial) = 35.
- Held-out negatives were byte-verified against `origin/tam-ghep` copies; mismatches: 0.

## 2. Threshold comparison (checker logic unmodified)

| Threshold | True Receipts Accepted | Recall | Negative Rejected | Specificity |
|---:|---:|---:|---:|---:|
| 3/8 | 171/200 | 85.5% | 14/35 | 40.0% |
| 4/8 | 146/200 | 73.0% | 19/35 | 54.29% |
| 5/8 | 119/200 | 59.5% | 22/35 | 62.86% |
| 6/8 | 108/200 | 54.0% | 24/35 | 68.57% |
| 7/8 | 101/200 | 50.5% | 26/35 | 74.29% |

Recall by OCR source at each threshold:

| Threshold | SROIE (80) | WildReceipt (120) |
|---:|---:|---:|
| 3/8 | 80/80 | 91/120 |
| 4/8 | 80/80 | 66/120 |
| 5/8 | 80/80 | 39/120 |
| 6/8 | 72/80 | 36/120 |
| 7/8 | 71/80 | 30/120 |

## 3. Hard Negative samples incorrectly ACCEPTED at threshold 5/8

| Sample | Tier | Score | Why it passed |
|---|---|---:|---|
| `neg_29_b2b_price_quotation.txt` | Tier 3 (Hard Adversarial) | 8/8 |  |
| `neg_30_proforma_invoice.txt` | Tier 3 (Hard Adversarial) | 8/8 |  |
| `neg_31_purchase_order.txt` | Tier 3 (Hard Adversarial) | 8/8 |  |
| `neg_32_menu_updated_date_sst.txt` | Tier 3 (Hard Adversarial) | 5/8 | Score 5/8 meets threshold (5), but rejected: no TOTAL amount found or document looks like a statement | Missing TOTAL keyword with monetary amount (+3) |
| `neg_33_delivery_order_priced.txt` | Tier 3 (Hard Adversarial) | 8/8 |  |
| `neg_34_telecom_monthly_bill.txt` | Tier 3 (Hard Adversarial) | 8/8 |  |
| `neg_35_car_repair_estimate.txt` | Tier 3 (Hard Adversarial) | 8/8 |  |

Total Tier-3 Hard Adversarial: 7; rejected at 5/8: 0.

## 4. Negative specificity by tier at 5/8

| Tier | Rejected | Total | Specificity |
|---|---:|---:|---:|
| Dev (W2) | 5 | 8 | 62.5% |
| Tier 1 (Easy) | 10 | 10 | 100.0% |
| Tier 2 (Medium) | 7 | 10 | 70.0% |
| Tier 3 (Hard Adversarial) | 0 | 7 | 0.0% |

## 5. Assessment

- At 5/8: Recall 59.5% vs Specificity 62.86%.
- Raising the threshold barely improves specificity (scores are discrete 0-8 and most negatives score far below 5) while it costs genuine-receipt recall.
- Lowering to 4/8 or 3/8 trades a large recall gain for a large specificity loss.
- Verify the CSV outputs for exact per-sample details.
