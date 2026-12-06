# SMART RECEIPT – 5-MINUTE STARTUP-PITCH PRESENTATION SCRIPT (ENGLISH) & SLIDE GUIDE

**Project:** Smart Receipt – Group 04 (Computational Thinking)  
**Format:** Demo-First Startup Pitch (**Live Demo: Feature -> How to Use -> Under-the-Hood Mechanism** -> **Slides: Coverage, 5-Model Comparison & Why Hybrid**)  
**Total Duration:** **4 minutes 50 seconds** *(10-second buffer under the 5:00 limit)*  
**Equal Speaker Split (3 Presenters + 1 Operator):**
* **Speaker 1 – Phương Anh (`0:00 – 1:35` · 95s · ~215 words):** Startup Hook + Live Demo Act 1 (Guardrail) & Act 2 (Extraction, Review/Edit & Arbiter).
* **Speaker 2 – Hà (`1:35 – 3:15` · 100s · ~225 words):** Live Demo Act 3 (`Other`-only categorization -> persistent `learned_rules.json` across 2 real receipts -> Save) + Slide 1 (200-Receipt Coverage, Guardrail & Parser Stress-Test).
* **Speaker 3 – Hân (`3:15 – 4:50` · 95s · ~220 words):** Slide 2 (5-Model COICOP Showdown `M1–M5`) + Slide 3 (Why Hybrid — `0.80` Gate & 4 Startup Pillars) + Slide 4 (Closing Pitch & Q&A Hold).
* **Operator – Nguyên:** Drives the live Web App (`main` production build / Render Cloud) and the 4-slide deck side-by-side (`Ctrl+Tab` / `Alt+Tab`).

---

## 1. Master Timeline & Stage Choreography (4:50)

| Time | Duration | Speaker | On Screen | Nguyên's Exact Operator Cues |
| :---: | :---: | :--- | :--- | :--- |
| **0:00 – 0:25** | 25s | **Phương Anh** | **Web App** (`Add new receipt` open and ready — no title slide!) | Keep cursor still on the clean Cartoon UI upload screen. |
| **0:25 – 0:50** | 25s | **Phương Anh** | Web: `Add new receipt` (Review Modal) | On *"Suppose a user accidentally uploads..."* -> click **`neg_01_restaurant_menu`** -> hover over pink **`REJECTED (3/8)`** badge & absent Save button -> press `Esc` / `✕` to close modal. |
| **0:50 – 1:35** | 45s | **Phương Anh** | Web: `Add new receipt` (Review Modal) | On *"Now let's upload a real receipt..."* -> click **`Demo Tự học #1 (X51005757346)`** -> glide cursor across **Store / Date (`2018-03-23`) / Total (`$26.10 · Matches!`)** -> click the **right-edge `>` arrow** on the modal to slide out **`Raw OCR Data`** for 3s, then click `<` to close it. |
| **1:35 – 2:45** | 70s | **Hà** | Web: Review Modal -> `All receipts` | 1) On *"Auto-classified items stay locked..."* -> point to locked items, then open yellow dropdown on **`DOUBLE EXT BOX...`** (`Other`) -> select **`[05] Furnishings...`**.<br>2) Point to **`learned_rules.json: 1 rule`** -> click **`Save receipt`** (bottom-right of modal).<br>3) On *"One month later..."* -> click purple **`→ Test Receipt #2 (X51007103641)`** right in the modal footer -> point to purple **`Learned (learned_rules.json · 0.85)`** badge!<br>4) Close modal (`Esc`) -> click **`Open All receipts →`** (5s) to show saved list. |
| **2:45 – 3:15** | 30s | **Hà** | **Slide 1** (`Ctrl+Tab`) | Switch to **Slide 1** (*Stress-Testing on 200 Real Multi-Domain Receipts*). |
| **3:15 – 3:55** | 40s | **Hân** | **Slide 2** | Advance to **Slide 2** (*5-Model COICOP Showdown* with 2 PNG charts). |
| **3:55 – 4:30** | 35s | **Hân** | **Slide 3** | Advance to **Slide 3** (*Why Hybrid Wins: The 0.80 Gate & 4 Pillars*). |
| **4:30 – 4:50** | 20s | **Hân** | **Slide 4** (Keep on screen during Q&A) | Advance to **Slide 4** (*Smart Receipt — Ready to Scale*). Leave displayed for Q&A. |

---

## 2. Full English Presentation Script (Startup-Pitch Tone)

> **Delivery Tips for All 3 Speakers:**
> - **Pace:** ~135–140 words/minute — confident, energetic, conversational (like pitching to investors, not reading a lab report).
> - **Pauses:** Pause 1 second right after every `[CUE]` so the audience's eyes catch what changed on screen!
> - **Structure:** Every live feature follows the 3-beat rhythm: **Feature -> How to Use -> Under-the-Hood Mechanism**.

---

### SPEAKER 1: PHƯƠNG ANH (`0:00 – 1:35` · 95 seconds · ~215 words)

#### [0:00 – 0:25] Startup Hook *(Web App `Add new receipt` already open on screen)*
> "Good afternoon, everyone. Imagine tracking expenses from dozens of real-world receipts every month — crumpled paper, weird abbreviations, blurry totals, even people accidentally uploading menus or quotes.
>
> Today's expense tools are trapped between two broken extremes: **pure AI burns API money and hallucinates numbers**, while **rigid rules collapse the moment they meet an unfamiliar receipt**.
>
> We are **Group 04 with Smart Receipt** — a Hybrid expense engine that guarantees **cent-level arithmetic accuracy**, **cuts nearly half of AI costs**, and **learns permanently from a single user click**. Instead of telling you, let us show you live."

#### [0:25 – 0:50] Demo Act 1 — Feature 1: Guardrail Junk Filter *(Feature -> How to Use -> Mechanism)*
> "**First feature: our Guardrail junk filter.**
>
> *How it works for the user:* just drag and drop a file. Suppose a user accidentally uploads a **restaurant menu** `[CUE: Nguyên clicks neg_01_restaurant_menu]`. Instantly — in under one millisecond — Smart Receipt flags **`REJECTED, 3 out of 8`**, explains exactly what is missing, and **blocks the Save button** so junk never pollutes your budget.
>
> *Under the hood:* instead of paying an LLM to ask 'is this a receipt?', **Stage 4** scores four structural signals out of 8 — a `TOTAL` line (+3), right-aligned prices (+3), a date (+1), and a tax keyword (+1) — with a threshold of `5 out of 8`."

#### [0:50 – 1:35] Demo Act 2 — Feature 2: Smart Extraction, Review & Edit *(Feature -> How to Use -> Mechanism)*
> "**Second feature: automated extraction with a clean Review-and-Edit workflow before saving.**
>
> *How to use it:* let's upload a real receipt — **MR. D.I.Y. from March 23rd, 2018** `[CUE: Nguyên closes rejected modal, clicks Demo #1: X51005757346]`. It opens in our review modal as an **Unsaved draft** so the user stays in control. You immediately see the store, date (`2018-03-23`), and **`$26.10` total** matching the sum of line items. If a blurry receipt misses a date or total, that field turns yellow with a **`Missing`** tag so users can fill it in or click one button to sync totals `[CUE: Nguyên clicks the right-edge > arrow on the modal to slide out Raw OCR Data for 3s, then clicks < to close]`.
>
> *Under the hood:* our **7-stage pipeline** normalizes OCR text, splits `Header / Body / Footer`, and runs a **Hybrid Item Parser**. Fast rules run first; only arithmetic mismatches trigger an LLM — guarded by a **strict Arbiter that only accepts prices actually printed on the receipt**, stopping AI hallucination. And every dollar is stored as **integer cents**, eliminating rounding drift.
>
> Next, Hà will show our killer feature: **one-click persistent learning**, plus how we stress-tested our system."

---

### SPEAKER 2: HÀ (`1:35 – 3:15` · 100 seconds · ~225 words)

#### [1:35 – 2:45] Demo Act 3 — Feature 3: `Other`-Only Categorization & Cross-Receipt Memory *(Feature -> How to Use -> Mechanism)*
> "Thank you, Phương Anh. **Our third feature — and our biggest retention hook — is COICOP categorization with persistent cross-receipt learning.**
>
> *How to use it:* look at the items table. Everything the engine already knows is **locked automatically** so users aren't overwhelmed. **Only unknown items predicted as `Other`** open a yellow dropdown — like this hardware extension box, `DOUBLE EXT BOX` `[CUE: Nguyên clicks dropdown -> selects [05] Furnishings]`. The user fixes it **once** to **Category 05: Household**. Notice two things immediately: the receipt total stays strictly conserved at **`$26.10`**, and **`learned_rules.json`** jumps to `+1 rule`. Now we click **Save receipt** `[CUE: Nguyên clicks Save receipt]`.
>
> *Now watch the magic.* One month later — **April 19th, 2018** — the user buys a **brand-new MR. D.I.Y. receipt** with 5 different items totaling **`$34.80`** `[CUE: Nguyên clicks purple button → Test Receipt #2 (X51007103641) in modal footer]`. Boom — the same item automatically gets a purple **`Learned (learned_rules.json · 0.85)`** badge for Category 05! Users never teach the app twice, even after restarting the server — and everything syncs straight to **All receipts** and **Dashboard** `[CUE: Nguyên closes modal -> clicks Open All receipts → (5s)]`.
>
> *Under the hood:* we persist a **two-tier atomic JSON memory** (`learned_rules.json`): Tier 1 matches the exact normalized name at `0.85`, while Tier 2 extracts unique out-of-vocabulary tokens at `0.70` — protected by a generic-word blocklist, conflict cancellation, and automatic unlearning if undone."

#### [2:45 – 3:15] Slide 1 — Stress-Testing on Real Multi-Domain Data `[CUE: Nguyên switches to Slide 1]`
> "A smooth demo isn't enough — investors and engineers demand real benchmarks. To fix our midterm coverage gap, we replaced the old 80-receipt set (which missed `4 out of 9` COICOP classes) with a **200-receipt multi-domain test set**: **80 Malaysian SROIE** plus **120 noisy US WildReceipt photos** — **701 labeled items, 163 distinct merchants, and 100% coverage of all 9 COICOP classes**, alongside 50 strictly separate WildReceipt Dev receipts with **zero overlap**.
>
> We report honest numbers across the whole pipeline:
> - On **35 negative samples** (including 7 adversarial B2B documents), Guardrail hits **100% recall on SROIE (`80/80`)**, while transparently revealing domain shift on WildReceipt (`32.5%`) and `62.86%` specificity due to 6 B2B quotations mimicking receipt geometry.
> - Our **Hybrid Item Parser** lifts SROIE arithmetic accuracy from **`77.5%` to `81.3%`** (`65/80`, zero regressions), boosts **Strict F1 by `+11.0` points (`26.5%` to `37.5%`)**, keeps **`65.5%` of receipts (`131/200`) LLM-free**, and our Arbiter safely blocks **14 price-mismatched LLM responses**.
>
> Now Hân will reveal our 5-model showdown — and why Hybrid is the clear winner."

---

### SPEAKER 3: HÂN (`3:15 – 4:50` · 95 seconds · ~220 words)

#### [3:15 – 3:55] Slide 2 — 5-Model COICOP Showdown `[CUE: Nguyên advances to Slide 2]`
> "Thank you, Hà. The biggest architectural decision in Smart Receipt is Stage 6: **how should we classify expenses across 9 COICOP categories?**
>
> We benchmarked **five competing models** on all **701 multi-domain items** — and verified the exact same ranking on the **617-item zero-leakage subset**:
> - **M1 (Raw Keyword Rule)** gets just **`34.2%`** — collapsing on ambiguity and OCR typos.
> - **M2 (Our Rule v8 Offline)** achieves an astonishing **`97.7%` inside SROIE at zero API cost** — beating even Pure AI (`87.7%`). But on out-of-domain US WildReceipt items, it drops to `33.7%` (`53.8%` overall) due to unseen vocabulary.
> - **M3 (Classical ML — TF-IDF + Logistic Regression)** scores only **`27.8%`**, `0.175` Macro-F1, and **`0.00` F1 on five rare classes (`02, 03, 06, 07, 13`)** — proving small, imbalanced multi-domain data breaks classical ML.
> - **M4 (Pure Agent — Gemini `3.5-flash-lite`)** sets the accuracy ceiling at **`88.4%`** (`0.891` Macro-F1) — **but** burns **100% API cost (`701/701`)**, loses to rules on SROIE (`87.7%`), and suffers a fatal single point of failure."

#### [3:55 – 4:30] Slide 3 — Why We Chose Hybrid (`0.80` Gate & 4 Pillars) `[CUE: Nguyên advances to Slide 3]`
> "On our separate **100-receipt multi-domain Dev set (`dev_100`)**, we discovered a clear signal: weak rule matches below `0.80` were only `63.3%` accurate, while strong matches `>= 0.80` reached **`88.3%`** (`+25` points). So we built **M5 Hybrid with a `0.80` confidence gate**: high-confidence rules and `learned_rules.json` run locally in under a millisecond; only `Other` and weak matches escalate to Gemini.
>
> **Four reasons Hybrid wins as a real product:**
> 1. **Near-ceiling accuracy:** **`85.9%` overall** and **`0.880` Macro-F1** — just `0.011` behind Pure Agent, **beating or tying Pure Agent in 5 out of 9 categories**, beating it by **`+7.3%` on SROIE (`95.0%`)**, with a **lower `Other` rate (`6.7%` vs `7.8%`)**.
> 2. **Superior unit economics:** slashes **45.8% of API calls on day one** — and thanks to `learned_rules.json`, **the longer users stay, the closer our AI cost drops to zero**.
> 3. **Zero downtime:** this very week Google deprecated `gemini-2.5-flash` with HTTP 404 errors. Pure Agent crashes to `0%`; Hybrid degrades gracefully to Rule v8 plus local memory.
> 4. **Privacy first:** routine purchases never leave the user's machine."

#### [4:30 – 4:50] Slide 4 — Closing Pitch `[CUE: Nguyên advances to Slide 4 and leaves it up for Q&A]`
> "In short, Smart Receipt doesn't blindly throw an LLM at every line. We combine **deterministic financial precision**, **cost-disciplined Hybrid AI**, and **persistent one-click memory** — backed by **522 passing automated tests**.
>
> We're ready to scale to multi-user Supabase sync and semantic Guardrail rules. Thank you — we'd love to answer your questions!"

---

## 3. Detailed Slide Deck Blueprint (Only 4 High-Impact Slides!)

> **Visual Theme Guideline (Match the Cartoon Web UI!):**
> - **Background:** Soft cream `#FFFBE6` or light mint `#E8F6EE` (clean, high contrast for projector).
> - **Card style:** White `#FFFFFF` cards with crisp dark ink border (`2px solid #111111`), rounded corners (`16px`), subtle solid drop shadow, and pastel accent pills (`#47D065` green, `#F3EE9C` yellow, `#D5CFFA` purple, `#FFC9D3` pink, `#BDEFF0` blue).
> - **Rule of thumb:** Max **25–35 words per slide** (besides tables/charts). Let visuals speak while presenters pitch!

---

### SLIDE 1 *(Shown at `2:45 – 3:15` · Speaker: Hà)*
* **Slide Title:** `Stress-Tested on Real Multi-Domain Data (200 Receipts & 35 Negatives)`
* **Subtitle:** `Fixing midterm gaps with 100% COICOP coverage and transparent cross-domain metrics`
* **Layout (2 Columns):**
  * **Left Column (55% width) — Coverage Upgrade Card:**
    * Big headline KPI pill: **`5/9 (55.6%) → 9/9 COICOP (100%)`**
    * Compact visual comparison bar / mini-table:
      * Old Test (`80` SROIE): missed `03, 06, 07, 13` (`0` items each)
      * **New Final Test (`200` receipts / `701` items):** `80` SROIE (Malaysia, 31%) + `120` WildReceipt (US noisy photos, 69%), **`163` unique merchants** (max chain `4.0% <= 5%`), every class `>= 11` items
      * Separate Multi-Domain Dev Set: **`100` receipts (`50` SROIE + `50` WildReceipt, `dev_100`, `444` items, `0%` overlap with Test)**
  * **Right Column (45% width) — Two Honest Pipeline Cards (Stacked):**
    * **Top Card (Yellow border) — Stage 4 Guardrail (`5/8` on 200 Test + 35 Negatives):**
      * `SROIE Recall:` **`100% (80/80)`** · `WildReceipt:` `32.5% (39/120)` *(Domain Shift: US `TAX` & OCR spaces)*
      * `Specificity:` **`62.86% (22/35)`** *(exposes 6 B2B Hard Negatives: Quotation, PO, Pro-forma)*
    * **Bottom Card (Green border) — Stage 5 Hybrid Item Parser (Rule vs. Cache Replay):**
      * `SROIE Arithmetic OK:` **`77.5% → 81.3% (+3.8 pp)`** (`65/80`, zero regressions)
      * `Items Strict F1:` **`26.5% → 37.5% (+11.0 pp)`** · `65.5%` (`131/200`) zero LLM prompt
      * **Arbiter Safety:** Blocked **`14/69` mismatched LLM prompts** (`0` invented numbers)

---

### SLIDE 2 *(Shown at `3:15 – 3:55` · Speaker: Hân)*
* **Slide Title:** `5-Model COICOP Showdown on 701 Multi-Domain Items`
* **Subtitle:** `Full benchmark (701 items) verified against zero-leakage subset (617 items)`
* **Layout (Top Charts 68% + Bottom Compact Strip 32%):**
  * **Top Left Visual:** Embed [`results/categorizer/chart_5_models_comparison.png`](file:///d:/Group-04---COMPUTATIONAL-THINKING/results/categorizer/chart_5_models_comparison.png) *(Accuracy, Macro-F1, Other %, API % across M1–M5)*
  * **Top Right Visual:** Embed [`results/categorizer/chart_per_class_f1_9_coicop.png`](file:///d:/Group-04---COMPUTATIONAL-THINKING/results/categorizer/chart_per_class_f1_9_coicop.png) *(Per-class F1 across all 9 COICOP categories)*
  * **Bottom 5-Model Quick Callout Table (1 compact row per model, highlight M5 in mint green `#DCFCE7`):**

| Model | Accuracy | SROIE / Wild | Macro-F1 (9) | `Other` | API Cost | Key Takeaway |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **M1** Raw Rule | 34.2% | 73.6% / 16.2% | 0.411 | 60.9% | 0% | Breaks on ambiguity & OCR |
| **M2** Rule v8 (Offline) | 53.8% | **97.7%** / 33.7% | 0.583 | 39.2% | 0% | Beats AI in-domain, fails OOV |
| **M3** TF-IDF + LogReg | 27.8% | 36.8% / 23.7% | 0.175 | 69.9% | 0% | **`0.00` F1** on rare `02, 03, 06, 07, 13` |
| **M4** Pure Gemini Agent | **88.4%** | 87.7% / **88.8%** | **0.891** | 7.8% | 100% | High cost + single point of failure |
| **M5 Hybrid v8 (`0.80`)** | **85.9%** *(84.3% clean)* | **95.0%** / 81.7% | **0.880** | **6.7%** | **54.2%** | **Wins/ties M4 in 5/9 classes, -45.8% API** |

---

### SLIDE 3 *(Shown at `3:55 – 4:30` · Speaker: Hân)*
* **Slide Title:** `Why Smart Receipt Chooses Hybrid Architecture`
* **Subtitle:** `Data-driven 0.80 confidence gate (tuned strictly on dev_100) delivers the optimal product frontier`
* **Layout (Top Architecture Flow Strip 32% + Bottom 2x2 Pillar Grid 68%):**
  * **Top Flow Diagram (Horizontal, crisp boxes):**
    `Receipt Item` -> **`learned_rules.json` (0.85 / 0.70)** -> **`Rule v8` (`conf >= 0.80`: 88.3% precision on dev_100)** -> *45.8% solved locally in `< 0.3 ms` (`$0`)*
    ↳ *Only `Other` & weak matches (`< 0.80`: 63.3% on dev_100) ->* **`Gemini 3.5-Flash-Lite` (54.2%)** -> *If API fails -> **Graceful Fallback to Rule v8***
  * **Bottom 2x2 Pastel Cards (4 Startup Pillars):**
    1. **Green Card — Near-Ceiling Quality:** `85.9%` Acc · `0.880` Macro-F1 (beats/ties M4 in `5/9` classes: `02, 03, 05, 07, 13`) · **`+7.3%` over Pure Agent on SROIE** · `Other 6.7% < M4 7.8%`.
    2. **Yellow Card — Compounding Unit Economics:** **-45.8% API calls on day 1** (up to **-95% in-domain**) — and every user correction saved to `learned_rules.json` pushes marginal AI cost toward **`$0`**.
    3. **Pink Card — Real-World Resilience:** Google deprecated `gemini-2.5-flash` (HTTP 404) this very week -> Pure Agent dies (`0%`), **Hybrid keeps running offline**.
    4. **Blue Card — Privacy & Explainability:** Routine items (`MILK`, `PANADOL`, `PETROL`) stay local; every label carries a transparent source badge (`Rule / Learned / AI`).

---

### SLIDE 4 *(Shown at `4:30 – 4:50` & Held Throughout Q&A · Speaker: Hân)*
* **Slide Title:** `Smart Receipt — Engineered for Real-World Scale`
* **Subtitle:** `Group 04 · Computational Thinking Final Presentation`
* **Layout (Top 4 Bold KPI Cards + Bottom 2-Column Summary):**
  * **Top Row — 4 Pastel KPI Cards:**
    * Card 1 (Blue): **`9 / 9 COICOP`** — `200 multi-domain receipts · 701 items · 163 merchants`
    * Card 2 (Green): **`85.9% / -45.8% API`** — `M5 Hybrid · 0.880 Macro-F1 · 6.7% Other`
    * Card 3 (Purple): **`1-Click Learn`** — `Persistent 2-tier memory (learned_rules.json)`
    * Card 4 (Yellow): **`522 Tests PASS`** — `479 core pipeline + 43 web, DB & persistence tests`
  * **Bottom Left — How We Solved the Problem:**
    * Exact `int cents` + Arbiter preventing AI price hallucination
    * Review-before-Save UX with `Other`-only persistent learning
    * Honest multi-domain benchmarking (full `701` + clean `617` zero-leakage)
  * **Bottom Right — Next Roadmap (Scale-Up):**
    * Semantic Guardrail layer (`TAX`, spaced decimals, B2B `QUOTATION / PO` blocklist)
    * Multi-user cloud sync (`Supabase` + Docker deployment)
    * Optional user "Report wrong category" feedback channel beyond `Other`

*(Optional Backup Slide 5 — hidden unless asked during Q&A: embed [`results/categorizer/chart_before_after_dev100.png`](file:///d:/Group-04---COMPUTATIONAL-THINKING/results/categorizer/chart_before_after_dev100.png) showing the exact Before/After `dev_100` jump from `79.0% -> 85.9%`!)*

---

## 4. English Q&A Cheat Sheet (Assigned by Role)

1. **Q:** *"Pure Agent M4 (`88.4%`) is still `2.5%` higher than Hybrid M5 (`85.9%`). Why not just use Pure Agent?"* -> **Hân / Thư:**
   > "For a `2.5%` accuracy trade-off (`0.011` Macro-F1), Hybrid cuts **45.8% of API costs immediately**, beats Pure Agent by **`+7.3%` on SROIE**, wins or ties in **5 of 9 COICOP classes**, lowers `Other` to **`6.7%` vs `7.8%`**, and survives API outages — Google literally deprecated `gemini-2.5-flash` this week, which would kill a Pure Agent app overnight."
2. **Q:** *"Did you tune the `0.80` Hybrid threshold on the test set?"* -> **Hân / Thư:**
   > "No — strictly zero test leakage. On our 100-receipt Dev set (`dev_100`, `444` items), rule matches below `0.80` had only `63.3%` precision (`47.1%` at `0.70`), whereas `>= 0.80` reached `88.3%`. So we locked `0.60` for offline mode and `0.80` as the Hybrid escalation gate before measuring on `test_200`."
3. **Q:** *"Why only let users edit `Other` items? What if an auto-categorized item is wrong?"* -> **Hà / Phương Anh:**
   > "For the MVP, locking high-confidence items keeps the review screen friction-free and protects `learned_rules.json` from accidental overwrites. Human effort focuses strictly on the uncertain `6.7%` `Other` items; in production, we'd add a secondary 'Flag misclassified item' flow without corrupting global rules."
4. **Q:** *"Could `learned_rules.json` learn a generic word like `DOUBLE` and misclassify future receipts?"* -> **Hà / Thư:**
   > "No — our OOV token learner has three tested safeguards (`13` unit tests): a `GENERIC_TOKENS` blocklist (`DOUBLE`, `LARGE`, `PACK`), it only fires when the main dictionary returns `Other`, and any token mapped to two conflicting categories is automatically dropped — plus undoing a label calls `unlearn_correction()`."
5. **Q:** *"Why did Guardrail drop to `32.5%` on WildReceipt and let 6 B2B documents through?"* -> **Phương Anh / Nguyên:**
   > "We intentionally reported honest cross-domain results instead of overfitting. WildReceipt uses US `TAX` instead of `GST/SST` and noisy OCR spaced decimals like `8 . 39`. Meanwhile, B2B quotations and purchase orders mirror retail receipt geometry — the clean fix is adding a semantic B2B keyword rejector and expanding `TAX`/decimal patterns, not tightening the score threshold."
6. **Q:** *"Is there any data leakage in the 200-receipt test set?"* -> **Phương Anh:**
   > "Zero overlap with `dev` or `dev_100` (verified by both ID and image hash). Our automated audit found `22/80` SROIE receipts (`12%` of items) had appeared in the older midterm test v1, so we transparently report both the full `701`-item score (`M5: 85.9%`) and the `0%`-exposed `617`-item subset (`M5: 84.3%`) — all rankings hold identically."

---

## 5. 3-Minute Pre-Stage Checklist (Before Presenting)
- [ ] **Clear `learned_rules.json`** (`POST /api/receipts/clear-learned` or delete `results/categorizer/learned_rules.json` / use a fresh account) AND keep **`GEMINI_API_KEY` unset** (or `SMART_RECEIPT_LLM=0`) during Demo Act 3 so `DOUBLE EXT BOX` on Receipt #1 (`X51005757346`) starts fresh in **`Other`** (yellow dropdown) instead of being pre-labeled by Gemini.
- [ ] **Open 2 adjacent tabs:** Tab 1 = Live Web App (`/receipts/new` on Render Cloud or `http://localhost:5173/receipts/new`), Tab 2 = 4-Slide Pitch Deck.
- [ ] **Do 1 timed dry run (target `4:45 – 4:50`)** with Phương Anh -> Hà -> Hân + Nguyên on clicks.
