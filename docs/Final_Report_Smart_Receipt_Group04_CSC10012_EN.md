# SMART RECEIPT: AN ARITHMETICALLY VERIFIED HYBRID SYSTEM FOR MULTI-DOMAIN RECEIPT PARSING AND COICOP 2018 EXPENSE CATEGORIZATION

**COURSE:** COMPUTATIONAL THINKING  
**Course Code:** CSC10012  
**Instructors:** Dr. Lê Trung Hoàng · M.Sc. Mai Anh Tuấn · M.Sc. Nguyễn Trọng Thuận  
**Class:** 25C04  
**Group:** Group 04  
**Members:**
- 20127212 – Dương Minh Anh Khôi
- 25127180 – Nguyễn Phương Anh
- 25127240 – Hiếu Anh Thư
- 25127318 – Huỳnh Thị Thanh Hà
- 25127324 – Nguyễn Ngọc Gia Hân
- 25127433 – Lê Hà Nguyên

*Ho Chi Minh City, December 2026*

---

## Abstract

Automated extraction and categorization of retail receipts from Optical Character Recognition (OCR) text remain challenging due to character corruption, irregular multi-line layouts, cross-country vocabulary shifts, and non-receipt document uploads. Purely rule-based pipelines degrade sharply on out-of-domain receipts, whereas purely Large Language Model (LLM) approaches incur full per-item API cost, risk numeric hallucination, and fail under service deprecation. This report presents **Smart Receipt**, a seven-stage modular hybrid system that converts raw eight-coordinate OCR receipt files into arithmetically verified expense records classified under the United Nations **COICOP 2018 Level 1** taxonomy. The system integrates an eight-point structural Input Guardrail, median-height semantic layout segmentation, exact integer-cent (`int cents`) accounting, an `Arbiter`-guarded Hybrid Item Parser that blocks unprinted LLM prices, a confidence-gated Hybrid COICOP Categorizer (`M5`) combining multi-domain local rules (`v8`) with batched Gemini escalation at an empirically derived `0.80` confidence gate, and a two-tier persistent user memory (`learned_rules.json`) exposed through an interactive Review–Edit–Save web interface. Evaluated on a hand-labeled multi-domain benchmark of **200 receipts** (`80` Malaysian SROIE + `120` US/UK WildReceipt, `701` items covering `9/9` COICOP classes) and **35 stratified negative documents**, the proposed Hybrid Categorizer (`M5`) achieves **`85.9%` overall accuracy** (`84.3%` on the `617`-item zero-exposure subset), **`0.880` Macro-F1** across all nine categories (within `0.011` of a Pure Gemini Agent while outperforming it by `+7.3` percentage points on in-domain SROIE receipts and beating or tying it in `5/9` categories), reduces the `Other` rate to **`6.7%`**, and eliminates **`45.8%` of LLM API calls**. Concurrently, the `Arbiter`-guarded Hybrid Item Parser nearly doubles exact item-structure extraction (`Strict F1`: `14.7% -> 28.4%`) while rejecting `15/15` hallucinated amounts, and automated verification confirms **461 passing tests** across core and web components.

**Keywords:** Receipt Information Extraction, Optical Character Recognition (OCR), COICOP 2018 Classification, Hybrid Rule–LLM Architecture, Exact Monetary Verification, Human-in-the-Loop Learning.

---

## 1. Introduction

### 1.1 Background and Problem Statement

#### 1.1.1 Noise and Structural Heterogeneity in Retail OCR

Digitizing retail receipts into structured personal-finance and bookkeeping records is tedious and error-prone when performed manually. Automating this process directly from Optical Character Recognition (OCR) output introduces four intertwined technical challenges: (1) low-level recognition noise, including character substitutions (e.g., `0` misread for `O`), spaced decimal numbers (`8 . 39`), and missing whitespace between concatenated product tokens; (2) irregular multi-line layouts where descriptions, quantities, unit prices, and line totals span multiple vertical bands; (3) cross-domain distributional shift across regions, currencies, tax conventions (`GST/SST` versus `TAX`), and merchant vocabularies; and (4) non-receipt inputs such as restaurant menus, bank statements, or business-to-business (B2B) quotations submitted alongside valid receipts.

#### 1.1.2 Research Objectives and Engineering Criteria

This project designs, implements, and empirically evaluates **Smart Receipt**, an end-to-end receipt understanding and expense categorization system aligned with the international **COICOP 2018 Level 1** standard [3]. The system is engineered to satisfy four measurable criteria:

- **Input Screening:** Reject non-receipt documents prior to downstream extraction in sub-millisecond time while documenting honest cross-domain and adversarial trade-offs.
- **Exact Arithmetic Integrity:** Preserve cent-level accounting conservation using exact integer minor units (`int cents`) and prevent LLM numeric hallucination during item parsing.
- **Cost-Efficient Multi-Domain Categorization:** Achieve competitive accuracy and balanced Macro-F1 across all nine target COICOP 2018 categories (`01, 02, 03, 05, 06, 07, 09, 11, 13`) while keeping unclassified (`Other`) rates below `15%`, minimizing external API calls, and retaining offline continuity.
- **Persistent Human-in-the-Loop Adaptation:** Provide an interactive Review–Edit–Save web workflow enabling users to complete missing OCR fields and resolve `Other` predictions into durable cross-receipt memory without polluting baseline dictionaries.

### 1.2 System Overview and Hybrid Paradigm

#### 1.2.1 Seven-Stage Modular Pipeline

Following computational decomposition, Smart Receipt is organized into seven sequential stages governed by a strict JSON schema contract:

- **Stages 1 & 2 – Ingestion and Normalization (`src/loader/`, `src/normalizer/`):** Parses eight-coordinate OCR bounding-box files, isolates malformed records with non-fatal warnings, normalizes lexical tokens, and converts all monetary quantities into integer cents.
- **Stage 3 – Semantic Layout Segmentation (`src/semantic_splitter/`):** Reconstructs reading lines via median-height vertical clustering and partitions lines into `HEADER`, `BODY`, and `FOOTER` regions.
- **Stage 4 – Structural Input Guardrail (`src/guardrail/`):** Computes an eight-point structural evidence score to filter non-receipt documents before extraction.
- **Stage 5 – Metadata Extraction, Hybrid Item Parsing, and Arithmetic Verification (`src/header_footer/`, `src/item_parser/`, `src/arithmetic.py`):** Extracts merchant name, transaction date, taxes, discounts, rounding adjustments, and total candidates; parses `BODY` items deterministically and selectively invokes an `Arbiter`-guarded LLM parser only when arithmetic verification fails or yields empty items.
- **Stage 6 – Hybrid COICOP Categorizer and Persistent Memory (`src/categorizer/`):** Consults persistent user memory (`learned_rules.json`) and high-confidence local rules (`v8`) before escalating ambiguous or `Other` items to a batched, cached Gemini classifier.
- **Stage 7 – Interactive Web Application (`backend/`, `frontend/`):** Exposes FastAPI endpoints and a React web client supporting draft review, missing-field completion, `Other`-only category editing persisted to disk, user authentication, and synchronized benchmark reporting.

#### 1.2.2 Rationale for Deterministic–LLM Hybridization

Single-paradigm solutions exhibit complementary structural weaknesses in receipt processing. Deterministic rule engines execute locally in under a millisecond with zero marginal cost and high precision on familiar retail vocabularies, yet suffer severe recall drops when exposed to unseen cross-country merchandise. Conversely, pure LLM agents generalize effectively across open-vocabulary English items, but incur `100%` external API cost, higher latency, risk of fabricating unprinted monetary values, and complete service outage when an external model endpoint is rate-limited or deprecated. A confidence-gated hybrid architecture resolves this trade-off by executing high-certainty decisions deterministically on-device while reserving guarded LLM inference strictly for genuine ambiguity.

### 1.3 Software Architecture and Reproducibility

#### 1.3.1 Core Pipeline Packages

The core seven-stage pipeline is implemented in Python 3.11+ using exclusively the Python standard library (including REST invocation via `urllib`) to minimize external dependency overhead and ensure deterministic reproducibility:

- **Ingestion, Normalization, and Orchestration (`src/loader/`, `src/normalizer/`, `src/schema/`, `src/pipeline/`):** Eight-coordinate OCR parsing, fault-tolerant warning capture, strict schema validation (`validate_record()`), modular stage registry (`STAGES`), and command-line execution (`python -m src`, `--strict`).
- **Layout Analysis and Metadata Extraction (`src/semantic_splitter/`, `src/header_footer/`):** Vertical coordinate clustering (`line_clustering.py`), anchor-based `HEADER`/`BODY`/`FOOTER` segmentation (`semantic_routing.py`, `body_anchor.py`), and merchant/date/total candidate extraction (`extractor.py`).
- **Screening, Item Parsing, and Accounting (`src/guardrail/`, `src/item_parser/`, `src/arithmetic.py`):** Eight-point structural Guardrail (`checker.py`), deterministic multi-line item parser with promotional noise filtering (`parser.py`), `Arbiter`-guarded LLM parser (`llm_parser.py`), and tolerance-bounded arithmetic checker (`check_totals()`).
- **Categorization and Persistent Memory (`src/categorizer/`):** Multi-domain COICOP rule engine (`categorizer.py`, v8), two-tier atomic memory (`learned_rules.json`), batched and cached Gemini fallback (`llm_fallback.py`), and external correction logging (`correction.py`).

#### 1.3.2 Application Layer and Evaluation Infrastructure

The interactive application layer comprises a FastAPI backend (`backend/app/routers/receipts.py`, `auth.py`, `dashboard.py`) paired with a Vite/React frontend (`DashboardPage`, `ReportsPage`, `AllReceiptsPage`, `AddReceiptPage`, `ReceiptReviewEditor`, `BudgetsPage`, `LoginPage`), Google/Supabase authentication services, and containerized Docker deployment. Scientific evaluation and regression testing are automated via dedicated scripts (`scripts/coverage_audit.py`, `scripts/evaluate_guardrail_w02_milestone1.py`, `scripts/compare_models.py`, `scripts/generate_final_charts_en.py`) and a `461`-test `pytest` verification suite.

---

## 2. Data Representation, Benchmark Construction, and Leakage Audit

### 2.1 Formal Input Representation and Exact Arithmetic

#### 2.1.1 Spatial OCR Ingestion

The pipeline ingests OCR `.txt` annotations adhering to the standard SROIE [1] and WildReceipt [2] quadrilateral convention: each line follows `x1,y1,x2,y2,x3,y3,x4,y4,<text>`, where `<text>` may itself contain literal commas. The Loader applies `split(",", 8)` to separate geometric coordinates safely, projects each quadrilateral into an axis-aligned bounding box `[x_min, y_min, x_max, y_max]`, and records malformed or empty lines in `validation.warnings` without interrupting processing. For plain-text receipt uploads lacking bounding coordinates on the web backend, synthetic top-down bounding boxes are generated automatically so every input traverses the identical seven-stage pipeline.

#### 2.1.2 Integer Minor-Unit Representation and Record Contract

All monetary quantities (`unit_price`, `line_total`, `subtotal`, `tax`, `discount`, `rounding`, `extracted_total`, `calculated_total`) are represented strictly as signed integers in the smallest currency unit (`int cents`; e.g., `26.10` is encoded as `2610`). Exact integer representation eliminates IEEE-754 binary floating-point drift during summation, arithmetic verification, and category-total conservation checks after human edits. Inter-stage communication is governed by `src/schema/schema.py`, where `validate_record()` enforces strict field typing and rejects unknown top-level keys across `receipt_id`, `guardrail`, `store`, `date`, `date_ambiguous`, `items`, `totals`, and `validation`. Every processed document concludes in exactly one of three validation states:

- **`OK`:** The document passes Guardrail screening and line-item summation (adjusted for tax, discount, and rounding within tolerance) matches an extracted receipt total.
- **`NEEDS_REVIEW`:** The document passes Guardrail screening but exhibits an arithmetic discrepancy, a missing date or total, or an ambiguous `DD/MM` versus `MM/DD` date; the web interface flags these fields for human verification prior to workspace persistence.
- **`REJECTED`:** The document fails Guardrail screening; downstream extraction is bypassed, `items` remains empty, explicit missing-signal reasons are returned, and saving to the workspace is disabled.

### 2.2 Multi-Domain Dataset Construction

#### 2.2.1 Addressing Class-Coverage Imbalance Across COICOP 2018

An initial single-domain SROIE evaluation split (`80` randomly sampled items) exhibited severe taxonomic sparsity: only `5/9` COICOP 2018 categories (`55.6%`) appeared in the test set, leaving **zero test instances** for categories `03` (Clothing and Footwear), `06` (Health), `07` (Transport), and `13` (Personal Care). Under such imbalance, aggregate accuracy masks complete blind spots on rare expenditure classes.

#### 2.2.2 Development and Test Partitioning (`dev_100` and `test_200`)

To enable statistically meaningful multi-domain evaluation across all nine COICOP categories, two strictly separated hand-labeled benchmarks were constructed by combining clean Malaysian retail scans from SROIE [1] with real-world smartphone receipt photographs from US/UK merchants in WildReceipt [2]:

- **Multi-Domain Test Set (`test_200`, `hand_labelled_test_200.csv`):** `200` receipts (`80` SROIE + `120` WildReceipt) totaling **`701` labeled line items** (`220` SROIE = `31.4%`; `481` WildReceipt = `68.6%`).
- **Multi-Domain Development Set (`dev_100`, `dev_100_hand_labelled.csv`):** `100` receipts (`50` SROIE + `50` WildReceipt) totaling **`444` labeled line items** (`420` non-`Other` items used for rule tuning, threshold calibration, and classical ML training). Programmatic verification confirms **`0/100` exact-ID overlap** and **`0/100` perceptual image-hash overlap** between `dev_100` and `test_200`.

[TABLE_CAPTION: Table 1. Class distribution across COICOP 2018 Level 1 categories comparing the initial single-domain test split, the multi-domain development set (dev_100), and the multi-domain test benchmark (test_200).]

| COICOP Code | Category Description (COICOP 2018 Level 1) | Initial Test (80 items) | `dev_100` (100 receipts) | `test_200` (200 receipts) | Meets R1 (>= 10) |
| :---: | :--- | :---: | :---: | :---: | :---: |
| `01` | Food and non-alcoholic beverages | 27 | 127 | **162** | Pass |
| `02` | Alcoholic beverages, tobacco and narcotics | 2 | 2 | **48** | Pass |
| `03` | Clothing and footwear | **0** | 6 | **35** | Pass |
| `05` | Furnishings, household equipment & maintenance | 5 | 87 | **71** | Pass |
| `06` | Health | **0** | 6 | **14** | Pass |
| `07` | Transport | **0** | 4 | **11** | Pass |
| `09` | Recreation, sport and culture | 3 | 16 | **34** | Pass |
| `11` | Restaurants and accommodation services | 26 | 150 | **267** | Pass |
| `13` | Personal care and miscellaneous goods | **0** | 20 | **22** | Pass |
| `Other` | Non-merchandise / unclear items | 17 | 24 | **36** | — |
| **Total** | *(includes 1 out-of-scope `08` item in test; 2 in dev)* | **80** | **444** | **701** | **9/9 (100%)** |

### 2.3 Automated Coverage and Leakage Audit

#### 2.3.1 Structural Quality Constraints (R1–R6)

Automated auditing via `scripts/coverage_audit.py` verifies benchmark quality against six formal constraints: **R1 (Class Coverage)** passes with all `9/9` COICOP classes containing `>= 11` test items (Table 1); **R4 (Merchant Diversity)** passes with `163/200` unique merchant keys and the largest retail chain (`UNIHAKKA`) capped at `4.0% <= 5.0%`; **R5 (Multi-Domain Composition)** passes via the `80/120` dual-country split; and **R6 (Layout Diversity)** passes with `141` multi-line items, `65` explicit tax lines, `17` rounding lines, `16` discount lines, `4` unpriced components, and `3` service charges.

#### 2.3.2 Historical Overlap Audit and Clean-Subset Protocol

Under leakage constraint **R3**, automated cross-checking confirms `0/80` SROIE test receipts appear in any development split (`dev_100` or earlier dev splits). However, `22/80` SROIE receipts (`84/701` items = `12.0%`) overlapped with an earlier single-domain SROIE evaluation split (`test v1`) inspected prior to benchmark expansion. Rather than discarding or concealing this historical exposure, all categorization benchmarks report results side-by-side on both the **complete `701`-item test set** and the **strictly zero-exposure `617`-item clean subset**.

---

## 3. Methodology

### 3.1 Structural Receipt Guardrail

#### 3.1.1 Eight-Point Scoring Formulation

Before invoking extraction or external APIs, `src/guardrail/checker.py` evaluates an additive structural evidence score $S(d) \in [0, 8]$ over document $d$:

[EQUATION: S(d) = 3 \cdot I_{\text{total}} + 1 \cdot I_{\text{date}} + \min(n_{\text{align}}, 3) + 1 \cdot I_{\text{tax}} | (1)]

where $I_{\text{total}} \in \{0, 1\}$ indicates a `TOTAL`, `GRAND TOTAL`, or `NETT TOTAL` keyword (excluding `SUBTOTAL`) paired with a monetary token within a three-line window; $I_{\text{date}} \in \{0, 1\}$ indicates a valid transaction date; $n_{\text{align}}$ counts price-ending lines whose right bounding-box coordinates cluster within `right_margin_tol = 25` pixels (capped at `3` points); and $I_{\text{tax}} \in \{0, 1\}$ indicates an explicit `GST`, `VAT`, or `SST` marker. A document is accepted if and only if $S(d) \ge \theta_{\text{guard}}$ (default $\theta_{\text{guard}} = 5$), $I_{\text{total}} = 1$, at least one candidate item line exists (including coded or two-line split items), and no account-statement pattern (`STATEMENT OF ACCOUNT`, `BALANCE B/F`) is detected.

#### 3.1.2 Stratified Adversarial Negative Benchmark

Early screening tests on only `8` negative samples yielded `8/8 = 100%` blocking, whose exact 95% Clopper–Pearson binomial confidence interval [4] spans `[63.1%, 100.0%]` — too wide to substantiate generalization. The original `8` files were therefore frozen as development negatives and augmented with **27 independent held-out negatives (`neg_09..neg_35`, `35` negatives total)** stratified across three difficulty tiers: **Tier 1** (`10` non-financial texts), **Tier 2** (`10` partial-financial non-receipts), and **Tier 3** (`7` *Hard Adversarial Negatives*: B2B Price Quotation, Pro-forma Invoice, Purchase Order, Updated Menu with Date & SST, Priced Delivery Order, Telecom Monthly Bill, and Car Repair Estimate).

### 3.2 Layout Segmentation and Metadata Extraction

#### 3.2.1 Vertical Line Clustering and Semantic Routing

Scattered OCR bounding boxes are grouped into logical reading lines by `src/semantic_splitter/line_clustering.py` using adaptive median-height vertical tolerances, mitigating mild camera tilt and scan skew. `semantic_routing.py` and `body_anchor.py` then identify lexical and geometric anchors to partition ordered lines into three semantic zones: `HEADER` (merchant identity, address, date), `BODY` (purchased line items), and `FOOTER` (subtotal, tax, discount, rounding, grand total, and payment summary).

#### 3.2.2 Merchant, Date, and Monetary Candidate Extraction

`src/header_footer/extractor.py` extracts merchant titles (`store`, merging multi-line brand names containing corporate suffixes such as `SDN BHD` or `ENTERPRISE`), normalizes transaction dates into ISO `YYYY-MM-DD` format while setting `date_ambiguous = True` whenever both day and month are `<= 12`, and collects all numeric `total_candidates` together with explicit `tax`, `discount`, and `rounding` integers for Stage 5 verification.

### 3.3 Arithmetic Verification and Arbiter-Guarded Hybrid Item Parsing

#### 3.3.1 Deterministic Parsing and Promotional Noise Filtering

`src/item_parser/parser.py` parses `BODY` lines into structured `(name, quantity, unit_price, line_total)` tuples. Informed exclusively by `dev_100` error analysis, the deterministic parser handles multi-line split items (item description positioned above quantity and unit price), trailing minus discount tokens (`11.60-`), OCR-spaced decimals (`8 . 39`), and a promotional noise filter removing loyalty messages, payment tender lines, and zero-value artifacts prior to categorization.

#### 3.3.2 Exact Arithmetic Conservation and Hallucination-Proof Arbiter

`src/arithmetic.py` invokes `check_totals()` in `src/item_parser/checker.py` to verify exact cent-level conservation against extracted total candidates $t \in T$ under both tax-excluded and tax-inclusive retail accounting conventions:

[EQUATION: \min_{t \in T} \min\Big(\big|(\sum_i p_i + \text{tax} - \text{disc}) - t\big|,\ \big|(\sum_i p_i - \text{disc}) - t\big|\Big) \le \tau | (2)]

[EQUATION: \tau = \max\big(\min(|r|, 10),\ 0\big)\ \text{cents} | (3)]

where $p_i$ is the integer-cent total of item $i$, $\text{tax}$ and $\text{disc}$ denote extracted tax and discount values, and $r$ is the extracted rounding adjustment bounded by `MAX_ROUNDING_TOLERANCE = 10` cents (`BASE_TOLERANCE = 0`). Whenever deterministic parsing yields empty items or violates Equation (2), `src/item_parser/llm_parser.py` escalates the `BODY` lines to Gemini behind a strict **Arbiter**: every numeric amount returned by the LLM must appear verbatim as a printed monetary token in the source OCR text; otherwise the LLM candidate is rejected and the deterministic baseline is preserved, preventing numeric hallucination by construction.

### 3.4 Hybrid COICOP 2018 Categorization and Persistent Memory

#### 3.4.1 Multi-Domain Rule Engine (v8) and Empirical Confidence Gate

`src/categorizer/categorizer.py` assigns each line item $(x, s)$ (item name $x$, store name $s$) to one of nine COICOP 2018 categories or `Other`. Guided strictly by `dev_100` (`444` items, zero access to `test_200`), Rule Engine `v8` introduces four improvements: (1) CamelCase segmentation and targeted short-word OCR digit repair (`T0P -> TOP`) scoped so long-word fuzzy matching (`PARACETAM0L`) remains intact; (2) US/UK retail lexicon expansion across all nine categories; (3) symmetric store-context rules (restaurant, supermarket, and automotive/car-wash store matchers) and priority tie-breakers resolving `01` (groceries) versus `11` (dining) ambiguity; and (4) explicit separation between Offline (`THRESHOLD = 0.60`) and Hybrid (`HYBRID_RULE_MIN_CONF = 0.80`) decision gates.

Calibrating Rule `v8` precision by confidence tier strictly on `dev_100` (`444` items) uncovered a decisive reliability discontinuity: weak rule matches below `0.80` (compound substring `0.65`, fuzzy OCR `0.70`, prefix match `0.75`) achieved only **`19/30 = 63.3%` precision** (with the `0.70` tier dropping to **`8/17 = 47.1%`**), whereas strong matches `>= 0.80` achieved **`249/282 = 88.3%` precision** — a **`+25.0` percentage-point jump**. This empirical boundary defines the proposed Hybrid routing policy $f_{\text{M5}}(x, s)$:

[EQUATION: f_{\text{M5}}(x, s) = \begin{cases} f_{\text{mem}}(x) & \text{if } x \in \text{Persistent Memory } (\text{conf} \ge 0.70) \\ f_{\text{rule}}(x, s) & \text{if } c_{\text{rule}}(x, s) \ge 0.80 \\ f_{\text{LLM}}(x, s) & \text{if } c_{\text{rule}}(x, s) < 0.80\ \text{and API available} \\ f_{\text{rule}}(x, s) & \text{otherwise (graceful offline fallback)} \end{cases} | (4)]

Escalated items are dispatched in batches of `25` items per request to `gemini-3.5-flash-lite` [6] with persistent response caching and explicit `LAST_ERROR` diagnostics.

#### 3.4.2 Two-Tier Atomic User Memory and Safeguards

User corrections from the Review interface are persisted atomically (via `.tmp` file replacement) to `results/categorizer/learned_rules.json` and reloaded automatically on startup across two priority tiers:

- **Tier 1 – Exact Normalized Name (`LEARNED_RULES`, confidence `0.85`):** Maps `normalize_name(x) -> category` and overrides baseline dictionaries on all subsequent receipts.
- **Tier 2 – Out-of-Vocabulary Token Learning (`LEARNED_TOKENS`, confidence `0.70`):** Extracts distinctive OOV tokens (`>= 4` characters, e.g., `CBD4110`, `ASAHI`) protected by three formal safeguards: (1) a `GENERIC_TOKENS` blocklist (`DOUBLE`, `LARGE`, `PACK`, `ITEM`, etc.); (2) activation strictly when the baseline dictionary predicts `Other`; and (3) automatic token cancellation if the same token is ever assigned to two conflicting categories. Reverting an item to `Other` invokes `unlearn_correction()` to prevent stale memory drift.

---

## 4. Experimental Evaluation and Results

### 4.1 Experimental Protocol and Evaluation Metrics

#### 4.1.1 Metrics and Statistical Grounding

All pipeline modules are evaluated on the locked `test_200` benchmark (`200` receipts, `701` items) and the `35`-document stratified negative set. Input Guardrail performance is measured by Recall (`TP / (TP + FN)`) on `test_200` and Specificity (`TN / (TN + FP)`) on the `35` negatives. Item parsing is evaluated by Receipt Arithmetic-OK Rate, Strict Item F1 (requiring exact name, quantity, and price agreement), and Amount-Only F1. Categorization performance is evaluated using overall accuracy, `617`-item zero-exposure clean accuracy, per-domain accuracy (`SROIE` vs. `WildReceipt`), `Other` rate (target `< 15%`), API invocation rate, and **Macro-F1 across all nine COICOP categories** (`664` non-`Other` ground-truth items):

[EQUATION: \text{Macro-}F_1 = \frac{1}{9} \sum_{k \in \mathcal{C}_9} \frac{2 \cdot \text{Precision}_k \cdot \text{Recall}_k}{\text{Precision}_k + \text{Recall}_k} | (5)]

where $\mathcal{C}_9 = \{\text{01, 02, 03, 05, 06, 07, 09, 11, 13}\}$. Macro-F1 weights rare and frequent expenditure classes equally, ensuring that collapse on minority categories cannot be hidden by high accuracy on dominant restaurant (`11`) or grocery (`01`) classes.

#### 4.1.2 Evaluated Categorization Models (M1–M5)

Using `scripts/compare_models.py`, five representative categorization paradigms were benchmarked identically on `test_200`:

- **M1 (Raw Keyword Rule):** Static exact-token keyword matching without store context, CamelCase splitting, or fuzzy OCR matching.
- **M2 (Rule v8 Offline):** Context-aware multi-domain Rule Engine `v8` at `THRESHOLD = 0.60`, requiring zero external API calls.
- **M3 (Classical ML – TF-IDF + Logistic Regression):** Character n-gram `(3, 5)` plus word and store TF-IDF features (`lowercase=False`) paired with `LogisticRegression(class_weight="balanced")` implemented via `scikit-learn` [5], trained strictly on the `420` non-`Other` items of `dev_100` and evaluated at probability threshold `>= 0.60`.
- **M4 (Pure Gemini Agent):** Routes `100%` of line items (`701/701`) directly to `gemini-3.5-flash-lite` [6], bypassing local dictionaries.
- **M5 (Proposed Hybrid v8, `gate = 0.80`):** Resolves persistent memory and strong Rule `v8` predictions (`>= 0.80`) locally in `< 0.3 ms` and escalates `Other` plus weak rule predictions (`< 0.80`) to batched Gemini inference.

### 4.2 Input Guardrail Threshold Sweep Results

#### 4.2.1 Recall–Specificity Trade-Off Across Thresholds

Table 2 summarizes the systematic sweep of threshold $\theta_{\text{guard}} \in \{3, 4, 5, 6, 7\}$ across `200` valid receipts and `35` stratified negative documents (`reports/guardrail_milestone1_report.md`).

[TABLE_CAPTION: Table 2. Input Guardrail threshold sweep across 200 multi-domain receipts and 35 stratified negative documents.]

| Score Threshold | Overall Recall (200 Receipts) | Domain Breakdown (SROIE / WildReceipt) | Specificity (35 Negatives) | Leaked Negatives | Trade-Off Analysis |
| :---: | :---: | :---: | :---: | :---: | :--- |
| `3 / 8` | 85.5% (171/200) | SROIE 80/80 · Wild 91/120 | 40.00% (14/35) | 21 leaked | Too permissive; passes 60% of non-receipts |
| `4 / 8` | 73.0% (146/200) | SROIE 80/80 · Wild 66/120 | 54.29% (19/35) | 16 leaked | Still admits menus and quotations |
| **`5 / 8` (Selected)** | **59.5% (119/200)** | **SROIE 80/80 (100%) · Wild 39/120 (32.5%)** | **62.86% (22/35)** | **13 leaked (6 Hard B2B)** | **Optimal in-domain SROIE recall; exposes cross-domain shift** |
| `6 / 8` | 54.0% (108/200) | SROIE 72/80 · Wild 36/120 | 68.57% (24/35) | 11 leaked | Begins falsely rejecting 8 valid SROIE receipts |
| `7 / 8` | 50.5% (101/200) | SROIE 71/80 · Wild 30/120 | 74.29% (26/35) | 9 leaked | Excessive false rejections on valid receipts |

#### 4.2.2 Cross-Domain and Adversarial Error Analysis

At the selected threshold `5/8`, Guardrail preserves **`100%` (`80/80`) recall on Malaysian SROIE scans** without false rejections while achieving `62.86%` (`22/35`) specificity against stratified negatives. Error analysis reveals two distinct structural boundaries: (1) recall on US/UK WildReceipt smartphone photos drops to `32.5%` (`39/120`) because US receipts print `TAX` rather than `GST/VAT/SST`, OCR introduces spaces around decimals (`8 . 39`), and perspective distortion drops `TOTAL` anchors; and (2) `6` of the `7` Tier-3 adversarial B2B documents (`neg_29..31, neg_33..35`) replicate retail receipt geometry identically, demonstrating that purely geometric heuristics cannot separate B2B quotations from retail receipts without a semantic document-type filter.

### 4.3 Hybrid Item Parser Evaluation

#### 4.3.1 Rule-Only vs. Arbiter-Guarded Hybrid Performance

Table 3 compares the deterministic Rule-Only Parser against the `Arbiter`-guarded Hybrid Item Parser on `test_200`.

[TABLE_CAPTION: Table 3. Deterministic Rule-Only vs. Arbiter-Guarded Hybrid Item Parser performance on 200 multi-domain test receipts.]

| Evaluation Metric (200 Test Receipts) | Rule-Only Parser | Hybrid Parser (Trigger + Arbiter) | Delta | Engineering Interpretation |
| :--- | :---: | :---: | :---: | :--- |
| Arithmetic OK (All 200 Receipts) | 68/200 (34.0%) | **72/200 (36.0%)** | `+4` receipts (`+2.0 pp`) | Recovers 4 SROIE receipts from `NEEDS_REVIEW` to `OK` |
| SROIE Subset (80 Clean Scans) | 62/80 (77.5%) | **66/80 (82.5%)** | **`+4` receipts (`+5.0 pp`)** | High scan legibility; minimal currency corruption |
| WildReceipt Subset (120 Photos) | 6/120 (5.0%) | 6/120 (5.0%) | `0` | Blurry OCR corrupts `$` into digits; routed safely to Review |
| **Items Strict F1 (Name + Qty + Price)** | 14.7% | **28.4%** | **`+13.7 pp` (~2x)** | Nearly doubles exact item-structure extraction accuracy |
| Items Amount-Only F1 | 60.8% | 60.8% | `0.0 pp` | **Arbiter blocked 15 hallucinated LLM prices** |
| Receipts Requiring Zero LLM Calls | 100% | **45.5% (91/200)** | Nearly half saved | LLM invoked strictly when rule verification fails |

#### 4.3.2 Hallucination Prevention and Selective Invocation

Triggering LLM parsing selectively only on arithmetic failures avoids external API calls entirely on **`45.5%` (`91/200`) of receipts**, raises SROIE Arithmetic-OK accuracy from `77.5%` to **`82.5%`**, and nearly doubles Strict Item F1 (`14.7% -> 28.4%`, `+13.7 pp`). Crucially, the verbatim-price `Arbiter` intercepted and discarded **`15` cases** in which the LLM fabricated or silently summed amounts not printed on the receipt, keeping Amount-Only F1 intact at `60.8%` with zero ungrounded monetary values entering downstream accounting.

### 4.4 Five-Model COICOP Categorization Benchmark

#### 4.4.1 Overall, Clean-Set, and Cross-Domain Performance

Table 4 and Figure 1 present the comparative evaluation of all five categorization models across overall accuracy (`701` items), zero-exposure clean accuracy (`617` items), per-domain breakdown, `Other` rate, Macro-F1, and API invocation cost.

[TABLE_CAPTION: Table 4. Comparative performance of five COICOP 2018 categorization architectures (M1–M5) on 200 multi-domain test receipts (701 items).]

| Model | Accuracy (701 Items) | Clean Set (617 Items) | SROIE (220 Items) | WildReceipt (481 Items) | `Other` Rate *(Target < 15%)* | Macro-F1 (9 COICOP) | Gemini API Calls |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **M1 – Raw Rule** | 34.2% (240/701) | 29.3% | 73.6% | 16.2% | 60.9% | 0.411 | 0% (0) |
| **M2 – Rule v8 (Offline)** | 53.8% (377/701) | 47.8% | **97.7%** | 33.7% | 39.2% | 0.583 | 0% (0) |
| **M3 – TF-IDF + LogReg** *(train 420 dev)* | 27.8% (195/701) | 26.6% | 36.8% | 23.7% | 69.9% | 0.175 | 0% (0) |
| **M4 – Pure Gemini Agent** | **88.4% (620/701)** | **88.2%** | 87.7% | **88.8%** | 7.8% | **0.891** | 100% (701) |
| **M5 – Hybrid v8 (`gate = 0.80`)** | **85.9% (602/701)** | **84.3%** | **95.0%** | **81.7%** | **6.7% (PASS)** | **0.880** | **54.2% (380 · -45.8%)** |

[IMAGE:chart_5_models_comparison_en.png|Figure 1. Five-model COICOP 2018 benchmark (M1–M5) comparing domain accuracy, nine-class Macro-F1, Other rate, and Gemini API invocation rate on 200 multi-domain receipts (701 items).]

#### 4.4.2 Per-Class F1 Analysis and Multi-Domain Development Set Impact

Table 5 and Figure 2 detail per-class F1 performance across all nine COICOP categories, while Figure 3 quantifies the accuracy gains obtained after expanding from a single-domain SROIE development set to multi-domain `dev_100` (`+50` WildReceipt receipts, `0%` test overlap) and Rule Engine `v8`.

[PAGE_BREAK]

[TABLE_CAPTION: Table 5. Per-class F1-Score across all nine COICOP 2018 categories (664 non-Other test items) comparing M1–M5.]

| COICOP Category | Support | M1 Raw Rule | M2 Rule v8 | M3 TF-IDF ML | M5 Hybrid (`0.80`) | M4 Pure Agent |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `01` Food & Non-Alcoholic | 162 | 0.31 | 0.55 | 0.48 | **0.87** | 0.91 |
| `02` Alcohol & Tobacco | 48 | 0.28 | 0.34 | **0.00** | **0.87** *(Ties M4)* | 0.87 |
| `03` Clothing & Footwear | 35 | 0.44 | 0.76 | **0.00** | **0.86** *(Beats M4)* | 0.84 |
| `05` Household & Hardware | 71 | 0.79 | 0.79 | 0.53 | **0.93** *(Beats M4)* | 0.89 |
| `06` Health & Medicine | 14 | 0.44 | 0.53 | **0.00** | **0.96** | 1.00 |
| `07` Transport & Fuel | 11 | 0.00 | 0.50 | **0.00** | **0.78** *(Ties M4)* | 0.78 |
| `09` Stationery & Culture | 34 | 0.65 | 0.68 | 0.16 | **0.89** | 0.94 |
| `11` Restaurants & Dining | 267 | 0.41 | 0.67 | 0.40 | **0.87** | 0.92 |
| `13` Personal Care | 22 | 0.36 | 0.44 | **0.00** | **0.88** *(Beats M4)* | 0.86 |
| **Macro-F1 (9 Classes)** | **664** | **0.411** | **0.583** | **0.175** | **0.880** | **0.891** |

[IMAGE:chart_per_class_f1_9_coicop_en.png|Figure 2. Per-class F1-Score across all nine COICOP 2018 categories comparing M2 (Rule v8), M3 (TF-IDF ML), M5 (Hybrid 0.80), and M4 (Pure Agent).]

[IMAGE:chart_before_after_dev100_en.png|Figure 3. Overall accuracy progression on 200 multi-domain test receipts before (single-domain SROIE dev) and after multi-domain dev_100 expansion and Rule v8 upgrades.]

Expanding development coverage with `50` WildReceipt receipts (`dev_100`) and upgrading the rule engine and hybrid gate lifted every adaptive architecture simultaneously (Figure 3): `M1` improved from `30.0%` to `34.2%` (`+4.3 pp`), `M2` from `46.6%` to `53.8%` (`+7.1 pp`), `M3` from `20.8%` to `27.8%` (`+7.0 pp`), and `M5 Hybrid` from `79.0%` to **`85.9%` (`+6.8 pp`)**.

---

## 5. System Verification, Discussion, and Threats to Validity

### 5.1 Architectural Trade-Off Analysis

#### 5.1.1 Accuracy, Macro-F1, and In-Domain Dominance of M5

The empirical results in Tables 4 and 5 expose clear structural failure modes across all single-paradigm baselines: **M2 (Rule v8)** achieves **`97.7%`** accuracy on in-domain SROIE scans at zero API cost yet drops to `33.7%` on unseen US/UK WildReceipt merchandise; **M3 (Classical ML)** collapses under small, imbalanced multi-domain supervision (`27.8%` overall, `Macro-F1 = 0.175`, **`0.00` F1 across five minority classes `02, 03, 06, 07, 13`**, and only `48.5%` accuracy even when probability thresholding is disabled to argmax); and **M4 (Pure Agent)** underperforms deterministic rules on Malaysian SROIE terminology (`87.7%` vs. `97.7%`). In contrast, **M5 Hybrid (`gate = 0.80`)** achieves **`85.9%` overall accuracy** (`84.3%` on the `617`-item zero-exposure subset) and **`0.880` Macro-F1** — trailing Pure Agent by only `0.011` — while **outperforming or tying Pure Agent in `5/9` COICOP categories** (`02, 03, 05, 07, 13`), beating Pure Agent by **`+7.3 pp` on SROIE (`95.0%` vs. `87.7%`)**, and reducing the `Other` rate to **`6.7%`** (lower than Pure Agent's `7.8%`).

#### 5.1.2 Unit Economics, Resilience, and Data Privacy

Beyond raw accuracy, three operational properties justify deploying `M5` over `M4`:

- **Compounding Cost Reduction:** `M5` eliminates **`45.8%` of Gemini API calls immediately** on multi-domain workloads (and up to `~95%` on familiar local merchants). As users resolve remaining `Other` items into `learned_rules.json`, marginal per-receipt inference cost decreases monotonically over time.
- **Graceful Degradation:** When `gemini-2.5-flash` was deprecated upstream (returning HTTP 404), a Pure Agent pipeline dropped to `0%` classified items, whereas `M5` migrated cleanly to `gemini-3.5-flash-lite` and automatically retains local Rule `v8` plus persistent user memory during any API outage or quota exhaustion.
- **Local Privacy and Provenance:** Routine household purchases (`MILK`, `PANADOL`, `PETROL`) are resolved entirely on-device, and every categorized line item exposes its provenance (`Rule`, `Learned`, or `AI`) for auditability.

### 5.2 Interactive Review Workflow and Automated Verification

#### 5.2.1 Human-in-the-Loop Review–Edit–Save Workflow

To prevent incomplete OCR scans from corrupting expense histories, uploaded receipts open on the web interface as **unsaved drafts (`auto_save: false`)** inside `ReceiptReviewEditor`. Missing `store`, `date`, or `total` fields are highlighted visually for manual completion with live arithmetic synchronization via `GET/PATCH /api/receipts/{id}` and `POST /api/receipts/save`. Category reassignment is restricted strictly to items initially predicted as `Other` — enforced symmetrically in both the UI (non-`Other` items are read-only) and backend endpoints (`/api/receipts/manual-label`, `/api/receipts/correct`, returning HTTP 400 on non-`Other` requests) — ensuring human corrections expand coverage via `learned_rules.json` without inadvertently overriding high-confidence baseline rules.

#### 5.2.2 Automated Regression Suite and End-to-End Scenarios

Software correctness is continuously verified across **461 automated tests** and clean frontend bundle compilation (`npm run build` / `vite build`: `59` modules compiled in `560 ms` with zero warnings):

- **Core Pipeline Verification (`417 passed, 20 subtests passed`):** Covers spatial OCR loading, normalization, schema validation, semantic splitting, Guardrail screening, header/footer extraction, deterministic and `Arbiter`-guarded item parsing, exact cent arithmetic, Categorizer `v8`, Hybrid gate `0.80`, five-model comparison, and atomic memory safeguards.
- **Backend API and Persistence Verification (`44 passed`):** Validates user authentication (`test_auth.py`), Guardrail upload rejection (`test_receipt_guardrail.py`), `Other`-only manual labeling (`test_manual_label.py`), restart durability (`test_learned_persistence.py`), and end-to-end Review–Edit–Save plus cross-receipt learning (`test_review_edit_and_learn.py`).
- **End-to-End Behavioral Scenarios:** (1) Uploading `neg_01_restaurant_menu` renders `REJECTED (3/8)` with explicit missing signals and locks persistence; (2) completing a missing `YYYY-MM-DD` date and syncing total transitions a draft from `NEEDS_REVIEW` to `OK`; (3) reassigning `DOUBLE EXT BOX 10Y 40/016 CBD4110 *S` (`Other -> 05`) on real `MR. D.I.Y.` receipt `X51005757346` (`2018-03-23`, `RM 26.10`) preserves exact total conservation (`2610 = 2610` cents) and persists to `learned_rules.json`, causing subsequent unseen receipt `X51007103641` (`2018-04-19`, `5` items, `RM 34.80`) to auto-classify the item as `05` with provenance `Learned (0.85)`; and (4) `ReportsPage` renders all verified benchmark metrics consistently.

### 5.3 Threats to Validity and Limitations

#### 5.3.1 Internal Validity and Historical Overlap

As documented in Section 2.3.2, `22/80` SROIE receipts (`84/701` items = `12.0%`) in `test_200` previously appeared in an earlier single-domain SROIE evaluation split. Reporting metrics side-by-side on the strictly zero-exposure `617`-item subset confirms that all comparative rankings hold without distortion: `M5` retains `84.3%` accuracy versus `88.2%` for `M4`, `47.8%` for `M2`, `29.3%` for `M1`, and `26.6%` for `M3`. Furthermore, `M3` (`TF-IDF + LogReg`) was constrained to `420` labeled training items from `dev_100` (with only `2–6` samples in rare classes `02, 03, 06, 07`), reflecting a genuine low-resource supervision regime rather than an inherent upper bound for supervised classifiers trained on tens of thousands of labeled retail items.

#### 5.3.2 External Validity, Cross-Domain Shift, and Adversarial B2B Boundaries

Two domain-shift boundaries remain explicit targets for future improvement: (1) on heavily degraded WildReceipt smartphone photos, Guardrail recall (`32.5%`) and Arithmetic-OK rate (`5.0%`) remain constrained by OCR currency-symbol corruption (e.g., `$` misread as `5` or `8`), spaced decimals, and absent `GST/VAT/SST` tokens; and (2) `6/7` adversarial B2B documents evade geometric Guardrail screening because their layout mirrors retail receipts. Both limitations are surfaced transparently to users via `NEEDS_REVIEW` flags rather than masked by unverified heuristics.

---

## 6. Conclusion, Future Work, and Author Contributions

### 6.1 Conclusion

#### 6.1.1 Summary of Scientific and Engineering Findings

Smart Receipt demonstrates that decomposing noisy retail receipt processing into strictly verified deterministic stages augmented selectively by guarded LLM inference achieves both scientific rigor and practical economy. By combining exact `int cents` accounting, an `Arbiter`-guarded Hybrid Item Parser (`Strict F1`: `14.7% -> 28.4%`, `15/15` hallucinated prices blocked, `45.5%` zero-LLM receipts), an empirically gated **Hybrid COICOP 2018 Categorizer M5 (85.9% accuracy, 0.880 Macro-F1 across 9/9 classes, 6.7% Other, -45.8% API calls)**, and atomic two-tier cross-receipt memory (`learned_rules.json`) within a verified `461`-test web platform, the system delivers near-LLM categorization accuracy while preserving local speed, privacy, and offline continuity.

### 6.2 Future Work

#### 6.2.1 Priority Directions for Production Scaling

Three concrete engineering extensions are prioritized for subsequent iterations: (1) incorporating a lightweight semantic document-type classifier into Stage 4 Guardrail to block adversarial B2B documents (`QUOTATION`, `PRO-FORMA`, `PURCHASE ORDER`, `ESTIMATE`) alongside US `TAX` and spaced-decimal normalization; (2) extending multi-tenant persistence for user receipts and individualized `learned_rules` profiles on managed Supabase storage and containerized Docker deployments; and (3) introducing a non-destructive user feedback queue enabling flagged corrections on non-`Other` predictions to undergo offline audit before modifying shared dictionary rules.

### 6.3 Author Contributions

#### 6.3.1 Technical and Research Responsibilities

Table 6 documents the technical engineering and research contributions of all six project members.

[TABLE_CAPTION: Table 6. Summary of technical engineering and research contributions by team member.]

| No. | Student ID | Full Name | Technical & Research Contributions |
| :---: | :---: | :--- | :--- |
| 1 | 20127212 | Dương Minh Anh Khôi | Designed and implemented `semantic_splitter` (vertical line clustering, `HEADER`/`BODY`/`FOOTER` routing) and `header_footer/extractor.py`; implemented Google/Supabase authentication, web `BudgetsPage`/`LoginPage` modules, and Docker containerization. |
| 2 | 25127180 | Nguyễn Phương Anh | Designed and implemented `loader`, `normalizer`, JSON `schema` contract, seven-stage `pipeline` orchestrator, and `RUN_GUIDE.md`; curated multi-domain `test_200` and `dev_100` datasets and coordinated repository-wide `pytest` integration. |
| 3 | 25127240 | Hiếu Anh Thư | Designed and implemented COICOP `categorizer.py` v8, batched cached `llm_fallback.py`, `correction.py`, two-tier atomic `learned_rules.json` memory, and empirical `0.80` Hybrid gate; built coverage/leakage auditing, five-model benchmark (`M1–M5`), 27 held-out Guardrail negatives, benchmark visualizations, and Review–Edit–Save + `Other`-only learning web workflow. |
| 4 | 25127318 | Huỳnh Thị Thanh Hà | Designed and implemented `item_parser` (`parser.py`, promotional noise filter, `checker.py`, `arithmetic.py`) and the `Arbiter`-guarded Hybrid LLM Parser; co-annotated `test_200`/`dev_100` and executed Rule vs. Hybrid item-parsing benchmarks on `test_200`. |
| 5 | 25127324 | Nguyễn Ngọc Gia Hân | Implemented interactive `DashboardPage`, `ReportsPage` (integrating verified Guardrail, Item Parser, and five-model `dev_100` benchmarks), and `EditableLabel`; synthesized cross-module evaluation results and project documentation visuals. |
| 6 | 25127433 | Lê Hà Nguyên | Designed and implemented the eight-point `guardrail/checker.py` module and executed the five-threshold Guardrail evaluation across `200` test receipts and `35` stratified negatives; implemented web `AllReceiptsPage` and `AddReceiptPage` interfaces. |

---

## References

[1] Z. Huang, K. Chen, J. He, X. Bai, D. Karatzas, S. Lu, and C. V. Jawahar, "ICDAR2019 Competition on Scanned Receipt OCR and Information Extraction," in *Proceedings of the International Conference on Document Analysis and Recognition (ICDAR)*, Sydney, Australia, 2019, pp. 1516–1520.

[2] H. Sun, Z. Kuang, X. Yue, C. Lin, and W. Zhang, "Spatial Dual-Modality Graph Reasoning for Key Information Extraction," *arXiv preprint arXiv:2103.14470* (WildReceipt Dataset), 2021.

[3] United Nations Statistics Division (UNSD), *Classification of Individual Consumption According to Purpose (COICOP) 2018*, Statistical Papers, Series M, No. 99, Department of Economic and Social Affairs, United Nations, New York, 2018.

[4] C. J. Clopper and E. S. Pearson, "The Use of Confidence or Fiducial Limits Illustrated in the Case of the Binomial," *Biometrika*, vol. 26, no. 4, pp. 404–413, 1934.

[5] F. Pedregosa, G. Varoquaux, A. Gramfort, V. Michel, B. Thirion, O. Grisel, M. Blondel, P. Prettenhofer, R. Weiss, V. Dubourg, J. Vanderplas, A. Passos, D. Cournapeau, M. Brucher, M. Perrot, and É. Duchesnay, "Scikit-learn: Machine Learning in Python," *Journal of Machine Learning Research*, vol. 12, pp. 2825–2830, 2011.

[6] Google DeepMind, *Gemini API Developer Documentation — Structured Text Generation and Lightweight Models*, Google AI for Developers, 2025–2026. Available: https://ai.google.dev/gemini-api/docs.
