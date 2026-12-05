# FINAL PROJECT REPORT: SMART RECEIPT – INTELLIGENT RECEIPT PARSING AND EXPENSE CATEGORIZATION SYSTEM

**COURSE:** COMPUTATIONAL THINKING  
**Course Code:** CSC10012  
**Instructors:** Dr. Lê Trung Hoàng · M.Sc. Mai Anh Tuấn · M.Sc. Nguyễn Trọng Thuận  
**Class:** 25C04  
**Group:** Group 04 – Ngu Long Cong Chua  
**Members:**
- 20127212 – Dương Minh Anh Khôi
- 25127180 – Nguyễn Phương Anh
- 25127240 – Hiếu Anh Thư
- 25127318 – Huỳnh Thị Thanh Hà
- 25127324 – Nguyễn Ngọc Gia Hân
- 25127433 – Lê Hà Nguyên

*Ho Chi Minh City, December 2026*

---

## 1. System Overview and Architecture

### 1.1 Problem Context and Objectives

#### 1.1.1 Real-World OCR Challenges in Retail Receipts

Manual expense entry from paper retail receipts is slow, repetitive, and error-prone for both personal finance tracking and retail bookkeeping. However, raw text produced by Optical Character Recognition (OCR) engines on real-world receipts is inherently noisy and irregular: characters are blurred or misread (such as `0` substituted for `O`), product names are heavily abbreviated or concatenated without whitespace, item descriptions and prices are frequently split across multiple lines, formatting conventions vary sharply across countries and merchants, and users occasionally upload non-receipt documents such as restaurant menus, account statements, or B2B price quotations.

#### 1.1.2 Project Goals and Success Criteria

The **Smart Receipt** project delivers an end-to-end software system that transforms messy OCR receipt text into structured, arithmetically verified expense records classified under the international **COICOP 2018 Level 1** taxonomy. The system enforces four core engineering criteria: (1) rejecting non-receipt inputs before expensive downstream stages; (2) guaranteeing exact cent-level arithmetic conservation without floating-point rounding drift or Large Language Model (LLM) numeric hallucination; (3) achieving strong multi-domain COICOP categorization while minimizing API cost and maintaining offline resilience; and (4) providing a human-in-the-loop Review–Edit–Save web experience with persistent cross-receipt learning.

### 1.2 Seven-Stage Modular Pipeline and Hybrid Strategy

#### 1.2.1 End-to-End Seven-Stage Processing Flow

Applying computational decomposition, the team structured Smart Receipt as a seven-stage modular pipeline connected by strict JSON schema contracts:

- **Stages 1 & 2 – Loader and Normalizer (`src/loader/`, `src/normalizer/`):** Parses eight-coordinate OCR bounding-box files, skips malformed lines safely with diagnostic warnings, normalizes text tokens, and converts all monetary values into integer minor units (`int cents`).
- **Stage 3 – Semantic Splitter (`src/semantic_splitter/`):** Clusters fragmented OCR boxes into logical reading lines along the vertical axis and partitions each receipt into `HEADER`, `BODY`, and `FOOTER` regions.
- **Stage 4 – Input Guardrail (`src/guardrail/`):** Evaluates an eight-point structural and semantic evidence score in under one millisecond to block non-receipt documents before extraction begins.
- **Stage 5 – Header/Footer Extractor, Hybrid Item Parser, and Arithmetic Checker (`src/header_footer/`, `src/item_parser/`, `src/arithmetic.py`):** Extracts store name, transaction date, taxes, discounts, and total candidates; parses line items via deterministic rules first, triggering an LLM parser guarded by an `Arbiter` only when arithmetic checks fail.
- **Stage 6 – Hybrid COICOP Categorizer and Persistent Memory (`src/categorizer/`):** Classifies items across nine COICOP 2018 categories or falls back safely to `Other`, consulting persistent user memory (`learned_rules.json`) and high-confidence local rules before escalating uncertain cases to Gemini.
- **Stage 7 – Web Application and Human-in-the-Loop Workflow (`backend/`, `frontend/`):** Exposes FastAPI endpoints and a React Cartoon UI enabling draft review, editing of missing fields (`store`, `date`, `total`, items), `Other`-only category assignment persisted to `learned_rules.json`, and synchronized benchmark reporting.

#### 1.2.2 Rationale for the Hybrid Architecture

Purely rule-based systems run instantaneously at zero cost and excel inside familiar domains, yet degrade sharply when encountering unseen vocabulary or cross-domain receipt layouts. Conversely, pure LLM agents understand out-of-vocabulary English products well, but incur 100% API cost, higher latency, numeric hallucination risk, and total service outage whenever an external model is rate-limited or deprecated. By routing routine, high-confidence cases through deterministic local engines and invoking guarded LLM layers selectively for genuinely ambiguous items, the Hybrid architecture achieves near-ceiling accuracy while preserving unit economics, privacy, and offline continuity.

### 1.3 Codebase Organization

#### 1.3.1 Core Pipeline Packages

The core seven-stage pipeline is written in Python 3.11+ using exclusively the Python standard library (including Gemini REST calls via `urllib`) to ensure clean reproducibility and minimal deployment friction:

- **`src/loader/` & `src/normalizer/`:** Eight-coordinate OCR file ingestion, malformed-line fault tolerance, and text/numeric normalization (Nguyễn Phương Anh).
- **`src/schema/` & `src/pipeline/`:** Formal JSON record schema, `validate_record()`, modular stage registry `STAGES`, CLI entrypoint `python -m src`, and `--strict` verification mode (Nguyễn Phương Anh).
- **`src/semantic_splitter/` & `src/header_footer/`:** Vertical line clustering, `HEADER/BODY/FOOTER` routing, and store/date/total extraction (Dương Minh Anh Khôi).
- **`src/guardrail/`:** Eight-point structural receipt filter and non-receipt rejection reasons (Lê Hà Nguyên).
- **`src/item_parser/` & `src/arithmetic.py`:** Line-item parsing, promotional/noise line filtering (`F-03 M1`), `Arbiter`-guarded `llm_parser.py`, and tolerance-bounded `check_totals()` (Huỳnh Thị Thanh Hà).
- **`src/categorizer/`:** Multi-domain `categorizer.py` v8, two-tier atomic `learned_rules.json` memory, batched cached Gemini fallback `llm_fallback.py`, and correction logging `correction.py` (Hiếu Anh Thư).

#### 1.3.2 Full-Stack Application, Evaluation, and Testing

- **`backend/` & `frontend/`:** FastAPI REST API (`routers/receipts.py`, `auth.py`, `dashboard.py`), React/Vite Cartoon UI (`DashboardPage`, `ReportsPage`, `AllReceiptsPage`, `AddReceiptPage`, `ReceiptReviewEditor`, `BudgetsPage`, `LoginPage`), and Supabase/Docker integration (Nguyễn Ngọc Gia Hân, Lê Hà Nguyên, Dương Minh Anh Khôi, Hiếu Anh Thư).
- **`scripts/` & `tests/`:** Automated coverage/leakage auditing (`coverage_audit.py`), Guardrail threshold evaluation (`evaluate_guardrail_w02_milestone1.py`), 5-model benchmarking (`compare_models.py`), chart generators (`generate_final_charts.py`, `generate_final_charts_en.py`), and 461 automated `pytest` tests.

---

## 2. Data Normalization, Schema Contract, and Multi-Domain Coverage Audit

### 2.1 OCR Input Representation and Exact Monetary Arithmetic

#### 2.1.1 Eight-Coordinate OCR Input Format

The system ingests OCR `.txt` files formatted according to the SROIE and WildReceipt convention: each line follows `x1,y1,x2,y2,x3,y3,x4,y4,<text>`, where `<text>` itself may contain commas. The Loader invokes `split(",", 8)` to extract the eight numeric coordinates cleanly, computes the axis-aligned bounding box `[x_min, y_min, x_max, y_max]`, and skips malformed or empty lines with explicit warnings recorded in `validation.warnings` rather than crashing. On the web backend, plain-text `.txt` uploads without coordinates are automatically converted into synthetic top-down OCR boxes so every upload benefits from the full seven-stage pipeline.

#### 2.1.2 Integer Cents Monetary Representation

Across the entire codebase, every monetary attribute (`unit_price`, `line_total`, `subtotal`, `tax`, `discount`, `rounding`, `extracted_total`, `calculated_total`) is stored strictly as an **integer in the smallest currency unit (`int cents`)** — for example, `26.10` is represented as `2610`. Using exact integers completely eliminates IEEE-754 binary floating-point drift during summation, arithmetic validation, and category-total conservation checks after user corrections.

### 2.2 JSON Schema Contract and Validation States

#### 2.2.1 Strict JSON Record Contract

To enable parallel development across six team members without integration drift, `src/schema/schema.py` defines a strict record contract enforced by `validate_record()`, which rejects unexpected top-level keys or invalid value types. Every finalized record contains `receipt_id`, `guardrail` (`is_receipt`, `score`, `reasons`), `store`, `date`, `date_ambiguous`, `items` (each with `name`, `quantity`, `unit_price`, `line_total`, `category`, `confidence`), `totals`, and `validation`. User correction logs are deliberately stored outside the main record to preserve schema purity.

#### 2.2.2 Validation Status Transitions (OK, NEEDS_REVIEW, REJECTED)

- **`OK`:** The document passed Guardrail and the computed sum of line items (adjusted for tax, discount, and rounding within tolerance) matches an extracted receipt total.
- **`NEEDS_REVIEW`:** The document is a valid receipt, but exhibits an arithmetic discrepancy, missing date/total, ambiguous `DD/MM` vs. `MM/DD` date, or missing total candidate; the Review UI highlights these fields in yellow for user confirmation prior to saving.
- **`REJECTED`:** The document failed Guardrail; downstream extraction stages are skipped, `items` remains empty, explicit rejection reasons are surfaced, and workspace persistence is blocked.

### 2.3 Multi-Domain Dataset Expansion and Leakage Audit

#### 2.3.1 Expanding Label Coverage from 5/9 to 9/9 COICOP Classes

During midterm evaluation, the original 80-item randomly sampled SROIE test set suffered severe class-coverage gaps: only `5/9` COICOP categories (`55.6%`) were represented, leaving **zero test samples** for categories `03` (Clothing), `06` (Health), `07` (Transport), and `13` (Personal Care). To resolve this feedback decisively, the team curated a new hand-labeled **200-receipt multi-domain test benchmark (`hand_labelled_test_200.csv`, 701 labeled items)** combining **80 Malaysian SROIE receipts (clean scans, 220 items = 31%)** and **120 US/UK WildReceipt receipts (noisy real-world photos, 481 items = 69%)**. In parallel, a dedicated multi-domain development set **`dev_100` (`dev_100_hand_labelled.csv`, 100 receipts = 50 SROIE + 50 WildReceipt, 444 labeled items / 420 non-Other items)** was constructed and programmatically verified to have **0/100 exact-ID overlap and 0/100 image-hash overlap** with `test_200`.

| COICOP Code | Category Description (COICOP 2018 Level 1) | Old Test (80 items) | `dev_100` (100 receipts) | `test_200` (200 receipts) | Meets R1 (>= 10) |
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

#### 2.3.2 Multi-Domain Coverage and Data Leakage Audit (R1–R6)

Automated auditing via `scripts/coverage_audit.py` confirms full compliance with all structural quality rules: **R1 PASS** (all `9/9` COICOP classes contain >= 11 test items), **R4 PASS** (`163/200` distinct merchant keys, with the largest chain `UNIHAKKA` accounting for `4.0% <= 5%`), **R5 PASS** (dual-country multi-domain mix), and **R6 PASS** (real layout diversity including `141` multi-line items, `65` tax lines, `17` rounding lines, `16` discount lines, `4` unpriced components, and `3` service charges). For leakage rule **R3**, while `0/80` SROIE test receipts appear in any dev split, `22/80` SROIE receipts (`84/701` items = `12%`) overlapped with the older midterm `test v1` split. To uphold strict scientific integrity, all categorization metrics are reported side-by-side on both the **full 701-item set** and the **zero-exposure clean subset of 617 items**.

---

## 3. Core Pipeline Modules (Guardrail, Splitter, Extractor, and Item Parser)

### 3.1 Input Guardrail and Evaluation on 35 Stratified Negatives

#### 3.1.1 Eight-Point Structural Evidence Scoring

`src/guardrail/checker.py` distinguishes genuine retail receipts from non-receipt documents using four structural and keyword signals totaling 8 points: a `TOTAL / GRAND TOTAL / NETT TOTAL` keyword (excluding `SUBTOTAL`) paired with a monetary amount within a three-line window (`W_TOTAL = 3`), a valid transaction date (`W_DATE = 1`), right-aligned price-ending lines clustered within `right_margin_tol = 25` pixels (`+1` per line up to `W_ALIGN_MAX = 3`), and a tax keyword `GST/VAT/SST` (`W_TAX = 1`). Acceptance requires `score >= 5`, at least one valid item line (including coded or two-line split items), presence of a total amount (`REQUIRE_TOTAL = True`), and absence of account-statement patterns (`STATEMENT OF ACCOUNT`, `BALANCE B/F`).

#### 3.1.2 Threshold Trade-Off Evaluation on 200 Test Receipts and 35 Negatives

Reporting `8/8 = 100%` blocking on the eight midterm negative samples risked severe small-sample overfitting (95% Clopper–Pearson confidence interval spanning `63.1%–100%`). Therefore, the team retained the original 8 files as `Dev Negatives` and authored **27 independent Held-out Negatives (`neg_09..neg_35`, 35 negatives total)** spanning three difficulty tiers: **Tier 1** (10 non-financial texts), **Tier 2** (10 partial-financial non-receipts), and **Tier 3** (7 *Hard Adversarial Negatives*: B2B Price Quotation, Pro-forma Invoice, Purchase Order, Updated Menu with Date & SST, Priced Delivery Order, Telecom Monthly Bill, and Car Repair Estimate). The table below summarizes the Milestone 1 threshold sweep (`reports/guardrail_milestone1_report.md`):

| Score Threshold | Overall Recall (200 Receipts) | Domain Breakdown (SROIE / WildReceipt) | Specificity (35 Negatives) | Leaked Negatives | Trade-Off Analysis |
| :---: | :---: | :---: | :---: | :---: | :--- |
| `3 / 8` | 85.5% (171/200) | SROIE 80/80 · Wild 91/120 | 40.00% (14/35) | 21 leaked | Too permissive; passes 60% of non-receipts |
| `4 / 8` | 73.0% (146/200) | SROIE 80/80 · Wild 66/120 | 54.29% (19/35) | 16 leaked | Still admits many menus and quotations |
| **`5 / 8` (Selected)** | **59.5% (119/200)** | **SROIE 80/80 (100%) · Wild 39/120 (32.5%)** | **62.86% (22/35)** | **13 leaked (6 Hard B2B)** | **Optimal in-domain SROIE recall; exposes cross-domain shift** |
| `6 / 8` | 54.0% (108/200) | SROIE 72/80 · Wild 36/120 | 68.57% (24/35) | 11 leaked | Begins falsely rejecting 8 valid SROIE receipts |
| `7 / 8` | 50.5% (101/200) | SROIE 71/80 · Wild 30/120 | 74.29% (26/35) | 9 leaked | Too strict; drops nearly half of valid receipts |

This transparent audit uncovers two concrete engineering boundaries: (1) on noisy US WildReceipt photographs, recall drops to `32.5%` because US receipts use `TAX` rather than `GST/VAT/SST`, OCR inserts spaces around decimals (`8 . 39`), and skewed photos drop `TOTAL` tokens; and (2) 6 of 7 adversarial B2B documents (`neg_29..31, neg_33..35`) replicate retail receipt geometry identically, motivating a semantic document-type filter in future iterations.

### 3.2 Semantic Splitter and Header/Footer Extraction

#### 3.2.1 Line Clustering and Semantic Region Routing

`src/semantic_splitter/` reconstructs clean top-to-bottom reading order from scattered OCR boxes via median-height vertical clustering (`line_clustering.py`), handling slightly rotated scans robustly. `semantic_routing.py` and `body_anchor.py` then detect structural anchors to segment lines into `HEADER` (store identity, address, date), `BODY` (purchased line items), and `FOOTER` (subtotal, tax, discount, rounding, grand total, and payment method).

#### 3.2.2 Header and Footer Metadata Extraction

`src/header_footer/extractor.py` extracts merchant names (`store`, merging two-line brand headers with corporate suffixes such as `SDN BHD` or `ENTERPRISE`), normalizes transaction dates (`date`) while flagging `date_ambiguous` whenever both day and month are <= 12, and gathers all numeric `total_candidates` along with `tax`, `discount`, and `rounding` adjustments for downstream arithmetic verification.

### 3.3 Hybrid Item Parser and Arithmetic Verification

#### 3.3.1 Rule-Based Item Parsing and Noise Filtering

In Stage 5, `src/item_parser/parser.py` parses `BODY` lines into `(name, quantity, unit_price, line_total)` records. Driven by `dev_100` error analysis, the parser supports multi-line split items (description above quantity/price), trailing minus discount amounts (`11.60-`), OCR-spaced decimals, and a noise filter (`F-03 M1`) that strips promotional lines, payment references, and zero-value noise before COICOP categorization.

#### 3.3.2 Arithmetic Verification and Arbiter-Guarded Hybrid LLM Parser

`src/arithmetic.py` delegates to `check_totals()` in `src/item_parser/checker.py`, evaluating both tax-excluded (`subtotal + tax - discount`) and tax-inclusive (`subtotal - discount`) retail conventions under a strict tolerance cap (`BASE_TOLERANCE = 0`, `MAX_ROUNDING_TOLERANCE = 10` cents, `tolerance = max(min(abs(rounding), 10), 0)`). When rule output fails arithmetic checks or produces empty items, `src/item_parser/llm_parser.py` escalates the `BODY` lines to Gemini behind a strict **Arbiter** that only accepts LLM outputs if every single monetary amount appears verbatim in the receipt text. Benchmark results on `test_200` confirm substantial structural improvements without sacrificing numeric trustworthiness:

| Evaluation Metric (200 Test Receipts) | Rule-Only Parser | Hybrid Parser (Trigger + Arbiter) | Delta | Engineering Note |
| :--- | :---: | :---: | :---: | :--- |
| Arithmetic OK (All 200 Receipts) | 68/200 (34.0%) | **72/200 (36.0%)** | `+4` receipts (`+2.0 pp`) | Rescues 4 SROIE receipts from `NEEDS_REVIEW` to `OK` |
| SROIE Subset (80 Clean Scans) | 62/80 (77.5%) | **66/80 (82.5%)** | **`+4` receipts (`+5.0 pp`)** | High scan clarity, minimal currency OCR corruption |
| WildReceipt Subset (120 Photos) | 6/120 (5.0%) | 6/120 (5.0%) | `0` | Blurry OCR misreads `$` as digits; safely flagged Review |
| **Items Strict F1 (Name + Qty + Price)** | 14.7% | **28.4%** | **`+13.7 pp` (~2x)** | Nearly doubles exact item-structure extraction accuracy |
| Items Amount-Only F1 | 60.8% | 60.8% | `0.0 pp` | **Arbiter safely blocked 15 hallucinated LLM prices** |
| Receipts Requiring Zero LLM Calls | 100% | **45.5% (91/200)** | Nearly half saved | LLM triggered strictly on suspicious rule outputs |

---

## 4. COICOP 2018 Categorization, 5-Model Comparison, and Persistent Memory

### 4.1 Multi-Domain Categorizer v8 and the 0.80 Confidence Gate

#### 4.1.1 Multi-Domain Rule Engine Upgrades (Categorizer v8)

`src/categorizer/categorizer.py` maps each parsed line item to one of nine COICOP 2018 categories (`01, 02, 03, 05, 06, 07, 09, 11, 13`) or falls back safely to `Other`. Guided strictly by `dev_100` (`444` items, zero access to `test_200`), the rule engine was upgraded to **v8** with four major enhancements: (1) CamelCase token splitting and short-word OCR digit repair (`T0P -> TOP`) scoped carefully so long-word fuzzy OCR (`PARACETAM0L`) remains intact; (2) US/UK retail vocabulary expansion across all nine categories; (3) symmetric store-context rules (`RESTAURANT_STORE_RE`, `SUPERMARKET_STORE_RE`, `CARWASH_STORE_RE`) and domain-priority tie-breakers resolving `01` vs. `11` food ambiguity; and (4) explicit separation of Offline and Hybrid confidence thresholds.

#### 4.1.2 Deriving the 0.80 Hybrid Confidence Gate Strictly on dev_100

Measuring Rule v8 precision across confidence levels on the **444 items of `dev_100`** revealed a stark accuracy boundary: weak rule matches below `0.80` (compound substring `0.65`, fuzzy OCR `0.70`, prefix `0.75`) achieved only **`19/30 = 63.3%` precision** (with the `0.70` tier at just **`8/17 = 47.1%`**), whereas strong matches `>= 0.80` achieved **`249/282 = 88.3%` precision** — a **`+25.0 pp` jump**. Consequently, Smart Receipt retains `THRESHOLD = 0.60` for purely Offline mode (`M2`) while locking **`HYBRID_RULE_MIN_CONF = 0.80`** for Hybrid mode (`M5`): high-confidence rules (`>= 0.80`) and learned memory resolve locally in `< 0.3 ms`, while `Other` and weak matches (`< 0.80`) are escalated to batched, cached `gemini-3.5-flash-lite` (25 items/request). If the API fails, the system automatically retains the local rule prediction.

### 4.2 Five-Model COICOP Benchmark (M1–M5)

#### 4.2.1 Experimental Setup and Evaluated Models (M1–M5)

Using `scripts/compare_models.py`, five competing categorization architectures were evaluated on all **701 items of `test_200`** (and cross-checked on the **617-item zero-exposure subset**):

- **M1 (Raw Keyword Rule):** Static exact-word matching without store context or fuzzy OCR.
- **M2 (Rule v8 Offline):** Context-aware Rule v8 + CamelCase splitting + fuzzy OCR at `THRESHOLD = 0.60`, zero API calls.
- **M3 (Classical ML – TF-IDF + Logistic Regression):** Character n-gram `(3, 5)` + word + store TF-IDF (`lowercase=False`) with `LogisticRegression(class_weight="balanced")`, trained on the `420` non-Other items of `dev_100` at probability threshold `>= 0.60`.
- **M4 (Pure Gemini Agent):** Sends 100% of items (`701/701`) directly to `gemini-3.5-flash-lite`, bypassing local rules entirely.
- **M5 (Proposed Hybrid v8, `gate = 0.80`):** Resolves `learned_rules.json` and strong Rule v8 matches (`>= 0.80`) locally and escalates `Other` plus weak matches (`< 0.80`) to Gemini.

#### 4.2.2 Overall Performance and Per-Class F1 Results Across 9 COICOP Categories

| Model | Accuracy (701 Items) | Clean Set (617 Items) | SROIE (220 Items) | WildReceipt (481 Items) | `Other` Rate *(Target < 15%)* | Macro-F1 (9 COICOP) | Gemini API Calls |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **M1 – Raw Rule** | 34.2% (240/701) | 29.3% | 73.6% | 16.2% | 60.9% | 0.411 | 0% (0) |
| **M2 – Rule v8 (Offline)** | 53.8% (377/701) | 47.8% | **97.7%** | 33.7% | 39.2% | 0.583 | 0% (0) |
| **M3 – TF-IDF + LogReg** *(train 420 dev)* | 27.8% (195/701) | 26.6% | 36.8% | 23.7% | 69.9% | 0.175 | 0% (0) |
| **M4 – Pure Gemini Agent** | **88.4% (620/701)** | **88.2%** | 87.7% | **88.8%** | 7.8% | **0.891** | 100% (701) |
| **M5 – Hybrid v8 (`gate = 0.80`)** | **85.9% (602/701)** | **84.3%** | **95.0%** | **81.7%** | **6.7% (PASS)** | **0.880** | **54.2% (380 · -45.8%)** |

[IMAGE:chart_5_models_comparison_en.png|Figure 1. Five-model COICOP benchmark (M1–M5) across domain accuracy, Macro-F1, Other rate, and API usage on 200 multi-domain receipts (701 items).]

The per-class F1 breakdown across all nine COICOP categories is presented below alongside Figure 2 and the Before/After `dev_100` progression in Figure 3:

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

[IMAGE:chart_per_class_f1_9_coicop_en.png|Figure 2. Per-class F1-Score across all 9/9 COICOP categories comparing M2, M3, M5 Hybrid, and M4 Pure Agent.]

[IMAGE:chart_before_after_dev100_en.png|Figure 3. Overall accuracy progression on 200 Test receipts before (old 120 SROIE Dev) and after expanding to multi-domain dev_100 + Rule v8.]

### 4.3 Justification for Selecting Hybrid Architecture M5

#### 4.3.1 Near-Ceiling Accuracy and In-Domain Dominance

Empirical results expose clear failure modes in every single-paradigm baseline: **M2 (Rule v8)** achieves an impressive **`97.7%`** inside SROIE at zero API cost yet drops to `33.7%` on unseen US WildReceipt vocabulary; **M3 (Classical ML)** collapses under small, imbalanced multi-domain data (`27.8%` overall, `Macro-F1 = 0.175`, **`0.00` F1 across five rare classes `02, 03, 06, 07, 13`**, and only `48.5%` even with argmax-only thresholding removed); and **M4 (Pure Agent)** trails rules on Malaysian SROIE receipts (`87.7%` vs. `97.7%`). By contrast, **M5 Hybrid (`gate = 0.80`)** achieves **`85.9%` overall accuracy** (`84.3%` zero-leakage clean) and **`0.880` Macro-F1** — trailing Pure Agent by only `0.011` — while **beating or tying Pure Agent in `5/9` COICOP classes** (`02, 03, 05, 07, 13`), outperforming Pure Agent by **`+7.3%` on SROIE (`95.0%` vs. `87.7%`)**, and driving the `Other` rate down to **`6.7%`** (even lower than Pure Agent's `7.8%`).

#### 4.3.2 Unit Economics, Graceful Degradation, and Privacy

- **Compounding Unit Economics:** M5 eliminates **`45.8%` of Gemini API calls immediately** on multi-domain workloads (and up to `~95%` on in-domain receipts). As user corrections accumulate in `learned_rules.json`, marginal per-receipt LLM cost converges steadily toward zero.
- **Graceful Degradation:** During our final sprint, Google deprecated `gemini-2.5-flash` (returning HTTP 404). Under an API outage, quota exhaustion, or deprecation event, a Pure Agent system drops to `0%` classified items, whereas M5 degrades smoothly to local Rule v8 plus persistent user memory with zero downtime.
- **Privacy and Explainability:** Everyday purchases (`MILK`, `PANADOL`, `PETROL`) never leave the local machine, and every assigned category displays a transparent provenance badge (`Rule`, `Learned`, or `AI`).

### 4.4 Persistent Cross-Receipt Learning and Web Review–Edit–Save UX

#### 4.4.1 Two-Tier Atomic JSON Memory (learned_rules.json)

To make user feedback durable across restarts without corrupting unrelated items, `src/categorizer/categorizer.py` writes a two-tier memory atomically (via `.tmp` rename) to `results/categorizer/learned_rules.json` and reloads it automatically on startup:

- **Tier 1 – Exact Normalized Name (`LEARNED_RULES`, confidence `0.85`):** Records `normalize_name(item_name) -> category` and takes highest priority before dictionary lookup on every subsequent receipt.
- **Tier 2 – Out-of-Vocabulary Token Learning (`LEARNED_TOKENS`, confidence `0.70`):** Extracts distinctive OOV tokens (`>= 4` chars, e.g., `CBD4110`, `ASAHI`) protected by three verified safeguards: (1) a `GENERIC_TOKENS` blocklist (`DOUBLE`, `LARGE`, `PACK`, `ITEM`, etc.); (2) activation strictly when the main dictionary returns `Other`; and (3) automatic token cancellation if the same token is ever mapped to two conflicting categories. Restoring an item to `Other` triggers `unlearn_correction()`, keeping `learned_rules.json` spotless.

#### 4.4.2 Review–Edit–Save Web UX and Cross-Receipt Learning Verification

On the web application (`FastAPI` + `React` Cartoon UI on `feature/han-frontend-web`, integrating with Google/Supabase authentication and Docker on `khoi_application_docker`), newly uploaded receipts open as **unsaved drafts (`auto_save: false`)** inside `ReceiptReviewEditor`. Users can inspect Guardrail results, fill or correct missing `Store`, `Date`, `Total`, and line-item amounts (with real-time arithmetic sync), and **edit categories exclusively on items predicted as `Other`** — strictly enforced in both the UI (non-`Other` items are locked read-only) and Backend APIs (`/api/receipts/manual-label`, `/api/receipts/correct`, returning HTTP 400 on non-`Other` attempts). End-to-end testing on two real `MR. D.I.Y.` receipts purchased one month apart validates the complete loop: labeling `DOUBLE EXT BOX 10Y 40/016 CBD4110 *S` from `Other` to `05` on Receipt #1 (`X51005757346`, `2018-03-23`, `RM 26.10`) conserves total spend (`2610 = 2610` cents) and writes `learned_rules.json`; opening brand-new Receipt #2 (`X51007103641`, `2018-04-19`, 5 items, `RM 34.80`) immediately auto-classifies the item as `05` with a purple `Learned (learned_rules.json · 0.85)` badge.

---

## 5. Practical Engineering Challenges and Mitigation Strategies

### 5.1 Cross-Domain and Model Reliability Challenges

#### 5.1.1 Cross-Domain Shift Between Malaysian SROIE and US WildReceipt

- **Challenge:** Expanding evaluation from clean Malaysian SROIE scans (`GST/SST` taxes, local retail terms) to real-world US/UK WildReceipt smartphone photos (tilted frames, `TAX` labels, concatenated CamelCase words, and OCR-spaced decimals like `8 . 39`) sharply degraded early versions of Guardrail, Item Parser, and Categorizer.
- **Solution:** Curated an isolated 50-receipt WildReceipt development split inside `dev_100` (`0%` overlap with `test_200`), implemented CamelCase splitting, short-word OCR `0 -> O` repair, symmetric store-context rules, and decimal-space handling in Parser/Categorizer v8, while reporting per-domain breakdowns transparently rather than hiding cross-domain gaps.

#### 5.1.2 LLM Numeric Hallucination and API Model Deprecation (HTTP 404)

- **Challenge:** During LLM-assisted item parsing, 15 test cases produced fabricated or summed amounts not printed on the receipt. Concurrently, Google deprecated `gemini-2.5-flash` (HTTP 404), causing earlier silent API failures.
- **Solution:** Enforced the `Arbiter` constraint in `llm_parser.py` to reject any LLM response containing unprinted amounts (`15/15` hallucinations blocked); migrated `llm_fallback.py` to `gemini-3.5-flash-lite` with 25-item batching, persistent JSON caching, explicit `LAST_ERROR` diagnostics, and graceful fallback to local Rule v8.

### 5.2 Evaluation Rigor and Human-in-the-Loop Safeguards

#### 5.2.1 Mitigating Small-Sample Overfitting and Leakage Transparency

- **Challenge:** The midterm `8/8 = 100%` Guardrail claim masked vulnerability to B2B documents resembling receipts, and reusing SROIE receipts introduced `22/80` receipts (`12%` of items) that had appeared in midterm `test v1`.
- **Solution:** Expanded negative testing to 35 stratified files (including 7 Hard Adversarial Negatives) to produce an honest threshold trade-off curve, and automated leakage auditing (`coverage_audit.py`) to publish both full `701`-item metrics and `0%`-exposed `617`-item metrics.

#### 5.2.2 Handling Missing Receipt Fields and Preventing Memory Pollution

- **Challenge:** Earlier upload flows failed outright when OCR missed a receipt date or total, the frontend Save button was a placeholder stub, `EditableLabel` stored edits only in RAM, and naive token learning risked poisoning future receipts via generic words (`DOUBLE`, `PACK`).
- **Solution:** Added `GET / PATCH /api/receipts/{id}`, wired real persistence in `POST /api/receipts/save` and `POST /api/receipts/manual-label`, built `ReceiptReviewEditor` with yellow `Missing` highlights and `Other`-only category editing, and enforced three-layer OOV token safeguards verified by 13 persistence unit tests.

---

## 6. Verification Results, Team Contribution, and Future Work

### 6.1 Automated and End-to-End Verification Results

#### 6.1.1 Automated Unit and Integration Test Suite (461 Tests PASS)

The team enforces code quality via `pytest` suites, pre-commit hooks on integration branches, and production frontend build checks, totaling **461 passing automated tests**:

- **Core Pipeline Suite (`tam-ghep`):** `417 passed, 20 subtests passed` covering Loader, Normalizer, Schema, Semantic Splitter, Guardrail, Header/Footer, Item Parser, Arithmetic Checker, Categorizer v8, Hybrid Gate `0.80`, Compare Models, and Persistent Memory.
- **Web Backend & Persistence Suite (`feature/han-frontend-web`):** `44 passed` verifying authentication (`test_auth.py`), Guardrail upload screening (`test_receipt_guardrail.py`), `Other`-only manual labeling (`test_manual_label.py`), restart persistence (`test_learned_persistence.py`), and full Review–Edit–Save plus cross-receipt learning on `X51005757346 -> X51007103641` (`test_review_edit_and_learn.py`).
- **Frontend Production Build (`frontend/`):** `npm run build` (`vite build`) compiles all 59 modules cleanly in `560 ms` with zero warnings or errors.

#### 6.1.2 End-to-End Web Application Verification Scenarios

- **Scenario 1 (Guardrail Junk Rejection):** Uploading `neg_01_restaurant_menu` immediately renders `REJECTED (3/8)` with explicit missing-signal reasons and locks the Save action. **Passed.**
- **Scenario 2 (Draft Review & Missing-Field Editing):** Opening a draft missing date/total displays yellow `Missing` tags; entering a valid `YYYY-MM-DD` date and syncing total transitions status from `NEEDS_REVIEW` to `OK` and saves cleanly to Workspace. **Passed.**
- **Scenario 3 (Cross-Receipt Learning via `learned_rules.json`):** Reassigning `DOUBLE EXT BOX...` (`Other -> 05`) on `X51005757346` preserves `2610 = 2610` cents and persists to disk; loading brand-new `X51007103641` auto-classifies the item as `05` with a purple `Learned (0.85)` badge. **Passed.**
- **Scenario 4 (Synchronized Benchmark Reports):** `ReportsPage` accurately presents all three verified group benchmarks (Guardrail 35 negatives, Hybrid Item Parser, and 5-Model COICOP on `Dev 100`). **Passed.**

### 6.2 Team Task Allocation and Contributions

#### 6.2.1 Six-Member Contribution Summary

| No. | Student ID | Full Name | Responsibilities & Deliverables | Completion |
| :---: | :---: | :--- | :--- | :---: |
| 1 | 20127212 | Dương Minh Anh Khôi | Developed `semantic_splitter` (vertical line clustering, `HEADER/BODY/FOOTER` routing) and `header_footer/extractor.py` (> 90% extraction accuracy). Built full-stack Google/Supabase authentication, redesigned Cartoon UI `BudgetsPage` & `LoginPage`, and configured Docker deployment. | 100% |
| 2 | 25127180 | Nguyễn Phương Anh | Developed `loader`, `normalizer`, JSON `schema` contract, 7-stage `pipeline` orchestrator, and `RUN_GUIDE.md`. Curated hand-labeled multi-domain `test_200` (200 receipts) and `dev_100` (100 receipts), coordinated repository-wide `pytest` checks, and leads Presentation Part 1. | 100% |
| 3 | 25127240 | Hiếu Anh Thư | Designed and implemented COICOP `categorizer.py` v8, batched cached `llm_fallback.py`, `correction.py`, two-tier persistent `learned_rules.json` memory, and `HYBRID_RULE_MIN_CONF = 0.80`. Built coverage auditing, 5-model benchmark (`M1–M5`), 27 held-out Guardrail negatives, high-DPI charts, and the Review–Edit–Save + `Other`-only learning web UX. | 100% |
| 4 | 25127318 | Huỳnh Thị Thanh Hà | Developed `item_parser` (`parser.py`, `F-03` noise filter, `checker.py`, `arithmetic.py`) and the `Arbiter`-guarded `Hybrid LLM Parser` blocking numeric hallucinations. Co-labeled `test_200`/`dev_100`, benchmarked Rule vs. Hybrid parsing on 200 test receipts, and leads Presentation Part 2. | 100% |
| 5 | 25127324 | Nguyễn Ngọc Gia Hân | Built `DashboardPage`, `ReportsPage` (integrating verified Guardrail, Item Parser, and 5-Model `Dev 100` benchmarks), and `EditableLabel`. Led project-wide evaluation synthesis, final presentation slides, and leads Presentation Part 3. | 100% |
| 6 | 25127433 | Lê Hà Nguyên | Developed the 8-point `guardrail/checker.py` module and executed the Milestone 1 evaluation across 200 test receipts + 35 negatives at five thresholds. Redesigned Cartoon UI `AllReceiptsPage` and `AddReceiptPage`, and serves as live Demo Operator. | 100% |

### 6.3 Conclusion and Future Work

#### 6.3.1 Summary of Achievements

Smart Receipt demonstrates how disciplined computational thinking solves a messy real-world document-processing problem reliably and economically. By combining exact `int cents` accounting, an `Arbiter`-guarded Hybrid Item Parser, a data-driven **Hybrid COICOP architecture M5 (`85.9%` accuracy, `0.880` Macro-F1, `6.7%` `Other`, `-45.8%` API calls)** validated across all `9/9` COICOP categories on 200 multi-domain receipts, and persistent two-tier cross-receipt memory (`learned_rules.json`) inside an intuitive Review–Edit–Save web app, the system achieves both strong technical rigor (461 passing tests) and practical product readiness.

#### 6.3.2 Future Work and Scaling Roadmap

Three concrete engineering extensions are prioritized for production scaling: (1) adding a semantic document-type filter in Guardrail to reject adversarial B2B documents (`QUOTATION`, `PRO-FORMA`, `PURCHASE ORDER`, `ESTIMATE`) alongside US `TAX` and spaced-decimal patterns; (2) completing multi-user persistence of receipts and personalized `learned_rules` profiles on Supabase and Docker; and (3) introducing a lightweight non-destructive feedback option allowing users to flag misclassified non-`Other` items without corrupting baseline dictionary rules.
