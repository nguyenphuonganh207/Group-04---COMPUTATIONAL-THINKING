# Smart Receipt – Kịch bản Thuyết trình Final & Nội dung Slide (5 Phút)

**Group 04 (Computational Thinking) · 3 Người thuyết trình: Phương Anh (Phần 1), Hà (Phần 2), Hân (Phần 3) · Người trực máy (Operator): Nguyên · Cập nhật số liệu thật: 04/12/2026**

---

## 1. Bảng Số liệu Thật Mới nhất (Chốt cho Final – 04/12/2026)

| Hạng mục | Số liệu thật đã kiểm chứng | Ghi chú khoa học & File bằng chứng |
| :--- | :--- | :--- |
| **Kiểm thử tự động (`pytest`)** | **417 / 417 PASS (100%)**, + 20 subtests | Đã bổ sung test bộ nhớ tự học bền vững, so sánh 5 mô hình, cổng Hybrid `0.80` và batch Gemini API. |
| **Độ phủ Bộ Test Final (200 hóa đơn)** | **200 hóa đơn (`80 SROIE + 120 WildReceipt`) / `701` món có nhãn** | Phủ **100% (`9/9`) nhóm COICOP** ($\ge 11$ món/nhóm), **163 cửa hàng khác nhau** (chuỗi lớn nhất `4.0% <= 5%`), **2 miền dữ liệu** (Malaysia `31%` + Mỹ `69%`). (`results/coverage_audit.md`) |
| **Tập `dev` đa miền mới (`dev_100`)** | **`100` hóa đơn (`50 SROIE + 50 WildReceipt mới`) / `444` món** | Kiểm tra **`0/100` trùng exact ID và `0/100` trùng hash stem** với `test_200`. |
| **Guardrail (Xóa con số `100%` nguy hiểm)** | **35 mẫu Negative (`8` Dev + `27` Held-out 3 tầng)** | Tại ngưỡng `5/8`: chặn **`10/10` (100%) Tier 1 Easy**, **`10/10` (100%) Tier 2 Medium**, và **`0/7` Tier 3 Adversarial Hard Negatives** (*Quotation, Pro-forma, Purchase Order, Menu kiểu mới*) $\rightarrow$ tổng **`28/35 (80.0%)`**, Recall SROIE **`96.2% (77/80)`**, WildReceipt **`39.2% (47/120)`** (Domain Shift do `TAX` & lỗi dấu cách OCR). (`results/guardrail_final_audit.md`) |
| **So sánh 5 Mô hình COICOP (sau `dev_100` + v8, `701` món)** | **M1:** `34.2%` \| **M2 (Rule v8):** `53.8%` \| **M3 (ML):** `27.8%` \| **M5 (Hybrid v8 `gate=0.80`):** **`85.9%`** \| **M4 (Agent thuần):** **`88.4%`** | **M5 Hybrid (`HYBRID_RULE_MIN_CONF=0.80` chọn trên `dev_100`)** đạt `Other = 6.7%` (thấp hơn cả M4 `7.8%`!), `Macro-F1 9 nhóm = 0.880`, **thắng/hòa M4 ở 5/9 nhóm COICOP** (`02, 03, 05, 07, 13`), **tiết kiệm `45.8%` API** và thắng M4 trên SROIE (`95.0%` vs `87.7%`). Bản sạch 0% rò rỉ (`617` món): M2 `47.8%`, M3 `26.6%`, M5 `84.3%`, M4 `88.2%`. |
| **Cơ sở chọn ngưỡng Hybrid (`0.80`) trên `dev_100`** | Khớp yếu `< 0.80` đúng `63.3%` (`0.70` chỉ `47.1%`) vs. khớp mạnh `>= 0.80` đúng **`88.3%`** trên `444` món `dev_100` | Tách 2 ngưỡng minh bạch: `THRESHOLD = 0.60` (Offline M2) và `HYBRID_RULE_MIN_CONF = 0.80` (Hybrid M5); nếu API lỗi tự rơi về kết quả luật. |

---

## 2. Phân bổ Thời gian & Điều khiển Sân khấu (4 phút 45 giây)

| Thời gian | Thời lượng | Người nói | Màn hình chiếu | Thao tác của Nguyên (Operator) |
| :---: | :---: | :--- | :--- | :--- |
| **0:00 – 1:30** | 90 giây | **1. Phương Anh** | **Slide 1 → Slide 2:** Bài toán, Pipeline 7 bước, Mở rộng Bộ Test 200 đơn (9/9 COICOP) & Kiểm định Guardrail 35 mẫu Negative | Mở sẵn **Slide 1** $\rightarrow$ Nghe *"To answer the feedback..."* bấm **Slide 2**. |
| **1:30 – 3:15** | 105 giây | **2. Hà** | **Slide 3 → Web Demo Trực tiếp:** Kiến trúc Hybrid (`llm_parser` + `categorizer v8` + `learned_rules.json`) & Demo Cặp Hóa Đơn Kép | Nghe *"Now Hà will show..."* bấm **Slide 3** (30s) $\rightarrow$ Nghe *"Let's see it live..."* bấm `Ctrl + Tab` sang **Web App**: chặn `neg_01` $\rightarrow$ mở **Đơn #1 (`X51005757346`)** sửa `DOUBLE EXT BOX` sang `05` $\rightarrow$ mở **Đơn #2 MỚI (`X51007103641`)** kiểm chứng **`🧠 Tự học (0.85)`** $\rightarrow$ bật chế độ **Hybrid Gemini AI**. |
| **3:15 – 4:45** | 90 giây | **3. Hân** | **Slide 4 → Slide 5 (Treo Q&A):** So sánh 5 Mô hình (`M1–M5`), Biểu đồ Trước/Sau `dev_100`, F1 9 nhóm COICOP & Executive Summary | Nghe *"Now Hân will present..."* bấm `Ctrl + Tab` về **Slide 4** (chèn 3 biểu đồ PNG mới) $\rightarrow$ 15 giây cuối bấm **Slide 5 (Executive Summary)** giữ nguyên suốt lúc Q&A. |

---

## 3. Chi tiết từng Slide & Lời thoại (Tiếng Anh ngắn gọn, dễ đọc trên sân khấu)

### Slide 1 & Slide 2 — Phương Anh (0:00 – 1:30, 90 giây)
* **Nội dung Slide 1:** `Smart Receipt (Group 04): Reliable Expense Pipeline from Messy OCR` — Sơ đồ Pipeline 7 bước (`Loader → Splitter → Guardrail → Extractor → Item Parser → COICOP Categorizer → Arithmetic Checker`) + chuẩn tiền xu nguyên (`int cents`).
* **Nội dung Slide 2:** `Addressing Midterm Feedback: Coverage & Honest Guardrail Audit`
  * **Cột trái (Độ phủ Bộ Test 200 đơn):** So sánh tập Test cũ (`80` đơn SROIE, khuyết 4/9 nhóm `03, 06, 07, 13`) $\rightarrow$ **Tập Test Final 200 đơn (`80 SROIE + 120 WildReceipt`, `701` món)** phủ **100% (`9/9`) nhóm COICOP**, 163 cửa hàng, 2 miền dữ liệu; bổ sung thêm **50 đơn WildReceipt vào `dev`** (`0%` trùng Test).
  * **Cột phải (Xóa con số `Guardrail 100%` nguy hiểm):** Bảng Guardrail trên **35 mẫu Negative (`8` Dev + `27` Held-out 3 tầng)**: chặn `10/10` Tier 1, `10/10` Tier 2, nhưng **`0/7` Tier 3 Adversarial Hard Negatives** (*Quotation, Pro-forma Invoice, Purchase Order*) $\rightarrow$ tổng **`28/35 (80.0%)`**; nêu thẳng giới hạn Domain Shift trên WildReceipt (`39.2%` vs `96.2%` SROIE).

#### Lời thoại (Phương Anh)
> Good afternoon, everyone. We are Group 04 with Smart Receipt — a seven-stage pipeline that turns raw OCR receipt text into verified expense reports, storing money as integer cents to prevent rounding errors.
>
> For our final presentation, we directly addressed both pieces of feedback from the midterm.
>
> First, test coverage. Our old 80-receipt test set was all Malaysian receipts and missed four out of nine COICOP categories. We built a new 200-receipt multi-domain test set — 80 SROIE receipts plus 120 WildReceipt English receipts, totaling 701 labeled items across 163 distinct merchants and 100% coverage of all 9 COICOP categories. We also added 50 separate WildReceipt receipts to Dev with zero overlap with Test.
>
> Second, our Guardrail 100% score on 8 samples was dangerously optimistic. We created 27 new held-out negative samples across three difficulty tiers, for 35 negatives total. At threshold 5 out of 8, the Guardrail blocks 100% of easy non-financial documents and 100% of medium partial-financial documents, but lets through 7 adversarial hard negatives like B2B Price Quotations and Pro-forma Invoices that mimic receipt geometry — giving an honest 28 out of 35, or 80% specificity. We also transparently report cross-domain drop on noisy WildReceipt photos due to US "TAX" labels and spaced decimals.
>
> Now Hà will show how our Hybrid Parser, Categorizer v8, and Persistent Memory work live on our web app.

---

### Slide 3 & Live Demo Web — Hà + Operator Nguyên (1:30 – 3:15, 105 giây)
* **Nội dung Slide 3 (30 giây):** `Hybrid Intelligence & Persistent Cross-Receipt Learning`
  * **Stage 5 (`parser.py` + `llm_parser.py`):** Lọc sạch dòng promo/nhiễu (`F-03 M1`), hỗ trợ giá có dấu trừ phía sau (`11.60-`), kết hợp LLM cứu đơn lệch số học (chỉ nhận số in thật trên bill).
  * **Stage 6 (`categorizer.py v8` + `llm_fallback.py`):** Luật ngữ cảnh (nhà hàng vs. siêu thị vs. rửa xe) + tách CamelCase + Fuzzy OCR; chỉ món rơi vào `Other` mới gọi **Gemini `3.5-flash-lite`** theo lô (có cache JSON).
  * **Persistent Memory (`learned_rules.json`):** Sửa 1 lần trên Hóa đơn #1 $\rightarrow$ lưu bền vững ra ổ cứng + học từ khóa OOV $\rightarrow$ tự nhận diện trên **Hóa đơn #2 hoàn toàn mới**!
* **Thao tác Live Demo trên Web (75 giây — Nguyên bấm khớp lời Hà):**
  1. **Test Guardrail:** Chạy `neg_01_restaurant_menu` $\rightarrow$ **`⛔ REJECTED (3/8)`**.
  2. **Test Bộ nhớ tự học Xuyên hóa đơn (2 tờ bill thật khác ngày):**
     * Mở **Hóa đơn #1 (`X51005757346` – MR. D.I.Y., ngày 23/03/2018, `RM 26.10`)**: món `DOUBLE EXT BOX 10Y 40/016 CBD4110 *S` đang là `⚠️ Other (0.00)`.
     * Đổi dropdown sang **`🛋️ [05] Gia dụng & Ngũ kim`** $\rightarrow$ tổng tiền bảo toàn `RM 26.10 = RM 26.10`, hệ thống lưu vào `learned_rules.json`.
     * Mở tiếp **Hóa đơn #2 MỚI (`X51007103641` – MR. D.I.Y., ngày 19/04/2018, `RM 34.80`, 5 món khác)** $\rightarrow$ món `DOUBLE EXT BOX...` lập tức hiện huy hiệu tím **`🧠 Bộ nhớ tự học (0.85) → [05]`** mà người dùng không cần sửa lại!
  3. **Test Hybrid Gemini AI (nếu kịp 15s):** Mở đơn `X51005442361` (`HH ASAHI`) thể hiện chế độ **Rule** (`Other`) vs **Hybrid AI** (`02 Rượu bia`).

#### Lời thoại (Hà)
> Thank you, Phương Anh. To handle messy layouts and unseen products without guessing blindly, we combined fast deterministic rules with a guarded LLM layer.
>
> In Stage 5, our Item Parser filters promo and noise lines before categorization, handles trailing minus discounts, and uses a Hybrid LLM Parser that only accepts prices actually printed on the receipt.
>
> In Stage 6, our Categorizer v8 adds CamelCase splitting and symmetric store-context rules — distinguishing restaurants, supermarkets, and car washes — plus persistent cross-receipt memory saved to `learned_rules.json`.
>
> Let's see it live on our redesigned web dashboard. First, uploading a restaurant menu is blocked immediately with REJECTED.
>
> Next, we demonstrate persistent learning across two different real receipts bought one month apart. On Receipt #1 — MR. D.I.Y. from March 23rd — the extension box is safely flagged as Other. We correct it once to Category 05 Household. The total stays conserved at RM 26.10, and the rule is saved to disk.
>
> Now we open a brand-new receipt — Receipt #2 from April 19th with five items and total RM 34.80. Immediately, the same item is classified automatically as Category 05 with a purple Memory badge at 0.85 confidence. Users never fix the same item twice, even after restarting the server.
>
> Now Hân will present our five-model comparison on the 200-receipt test set.

---

### Slide 4 & Slide 5 — Hân (3:15 – 4:45, 90 giây)
* **Nội dung Slide 4:** `5-Model Comparison on 200 Multi-Domain Receipts (701 Items, 9/9 COICOP)`
  * Chèn 2 biểu đồ sắc nét: `results/categorizer/chart_5_models_comparison.png` và `results/categorizer/chart_per_class_f1_9_coicop.png` *(kèm bảng nhỏ `chart_before_after_dev100.png` hoặc con số Trước/Sau)*.
  * Bảng chốt gọn:
    * **M1 (Rule thô):** `34.2%` | `Other 60.9%` | `Macro-F1 0.411`
    * **M2 (Rule v8):** `53.8%` *(SROIE **`97.7%`** / WildReceipt `33.7%`)* | `Other 39.2%` | `Macro-F1 0.583` | `0%` API
    * **M3 (TF-IDF + LogReg, train 420 dev):** `27.8%` | `Other 69.9%` | `Macro-F1 0.175` *(F1 = `0.00` ở 5 nhóm hiếm `02, 03, 06, 07, 13`)*
    * **M4 (Pure Gemini `3.5-flash-lite`):** **`88.4%`** *(SROIE `87.7%` / Wild `88.8%`)* | `Other 7.8%` | `Macro-F1 0.891` | `100%` API
    * **M5 (Proposed Hybrid v8 `gate=0.80`):** **`85.9%`** *(SROIE **`95.0%`** / Wild `81.7%`)* | **`Other 6.7% (<15%)`** | **`Macro-F1 0.880`** *(thắng/hòa M4 ở `5/9` nhóm!)* | **`54.2%` API (tiết kiệm `45.8%`!)**
    * *Lý do chọn ngưỡng `0.80` trên `dev_100`:* khớp yếu `< 0.80` chỉ đúng `63.3%` (`0.70` chỉ `47.1%`) vs. khớp mạnh `>= 0.80` đúng `88.3%`.
* **Nội dung Slide 5 (Treo suốt Q&A):** `Executive Summary & Key Takeaways` — 4 hộp: (1) Multi-Domain 200-Receipt Coverage (`9/9` COICOP) + 35 Negatives, (2) 7-Stage Modular Architecture & Persistent Memory, (3) 5-Model Scientific Findings (`M5 Hybrid 85.9%, Macro-F1 0.880, -45.8% API`), (4) Full-Stack MVP & `417/417` Tests PASS.

#### Lời thoại (Hân)
> Thank you, Hà. We benchmarked five models on all 701 items from our 200-receipt test set — and verified the exact same trends on the 617-item zero-leakage subset. All 417 automated unit tests pass.
>
> Look at the left chart: inside the Malaysian SROIE domain, our Rule v8 engine achieves 97.7% accuracy at zero cost — beating even Pure Gemini at 87.7%. However, on out-of-domain US WildReceipt items, both Rule v8 and Classical ML drop sharply due to domain shift, and TF-IDF Logistic Regression scores zero F1 on five rare classes: 02, 03, 06, 07, and 13.
>
> On our new 100-receipt multi-domain Dev set, we observed that weak rule matches below 0.80 had only 63.3% precision — and 47.1% at 0.70 — whereas strong matches at or above 0.80 reached 88.3%. So we separated two thresholds: 0.60 for offline mode, and a 0.80 confidence gate in Hybrid mode to escalate weak matches to Gemini.
>
> Our Hybrid M5 model reaches 85.9% accuracy, 0.880 Macro-F1 across all 9 categories — beating or tying Pure Agent M4 in five out of nine categories — and achieves a 6.7% Other rate, even lower than Pure Agent's 7.8%, while cutting API calls by 45.8% and still beating Pure Agent by +7.3% on SROIE receipts.
>
> Here is our one-page summary. Thank you, and we are happy to take your questions.

---

## 4. Bộ 6 Câu hỏi Phản biện (Q&A) Chuẩn bị Sẵn cho Final

1. **Hỏi:** *Agent thuần M4 đạt `88.4%` vẫn nhỉnh hơn M5 Hybrid (`85.9%`) `2.5%` — sao các em không dùng luôn Agent thuần?*
   * **Đáp (4 ý sắc bén):**
     1. **Thắng ngược trong miền & thắng/hòa `5/9` nhóm COICOP:** Trên SROIE, Hybrid (`95.0%`) thắng Agent thuần (`87.7%`) tới `+7.3%`; trên cả 200 đơn, Hybrid đạt Macro-F1 `0.880` (gần như ngang M4 `0.891`), thắng/hòa M4 ở 5 nhóm (`02: 0.87`, `03: 0.86`, `05: 0.93`, `07: 0.78`, `13: 0.88`) và có tỷ lệ `Other` thấp hơn M4 (`6.7%` vs `7.8%`).
     2. **Tiết kiệm `45.8%` chi phí API** trên tập đa miền (và tiết kiệm tới `95%` trên đơn SROIE cùng miền), chạy tức thì `< 0.3 ms` cho các món phổ thông.
     3. **Chống "chết trắng" khi API sập (Graceful Degradation):** Chính tuần này Google ngừng `gemini-2.5-flash` (HTTP 404). Khi API lỗi hoặc hết quota miễn phí, M4 sập về `0%` món biết nhãn, còn M5 tự rơi về Luật v8 + Bộ nhớ tự học `learned_rules.json` chạy offline hoàn toàn bình thường.
     4. **Quyền riêng tư & tính giải thích:** Không phải gửi 100% lịch sử mua sắm của người dùng lên đám mây khi luật cục bộ đã biết chắc chắn `MILK`, `PANADOL`, `PETROL`.
2. **Hỏi:** *Tại sao M3 (TF-IDF + Logistic Regression) điểm thấp (`27.8%`) và bị `0.00` F1 ở 5 nhóm `02, 03, 06, 07, 13`?*
   * **Đáp:** Tập huấn luyện `dev_100` chỉ có 420 dòng non-Other và bị mất cân bằng nặng (nhóm `02` chỉ 2 mẫu, `07` chỉ 4 mẫu, `03` & `06` chỉ 6 mẫu), trong khi hóa đơn Mỹ có từ vựng mới và lỗi OCR dính chữ nên xác suất dự đoán rơi dưới ngưỡng `0.60` (đẩy `69.9%` sang `Other`). Ngay cả khi bỏ ngưỡng (chỉ lấy argmax), M3 cũng chỉ đạt `48.5%`. Điều này chứng minh bài toán ít dữ liệu + đa miền cần **Rule + LLM Hybrid** hơn là Classical ML thuần túy.
3. **Hỏi:** *Guardrail của các em chỉ chặn được `28/35 (80%)` và lọt cả `7/7` mẫu Tier 3 Hard Negatives — vậy làm sao xử lý?*
   * **Đáp:** Chúng em cố tình tạo 7 mẫu đối kháng (*Quotation, Pro-forma Invoice, Purchase Order, Repair Estimate*) để chứng minh trung thực giới hạn của bộ lọc cấu trúc `0.44 ms`: các tài liệu này có bố cục hình học giống hệt hóa đơn thật (cột giá căn phải + thuế + `TOTAL`). Hướng xử lý không phải là tăng ngưỡng điểm (sẽ làm rớt hóa đơn thật), mà là bổ sung bộ từ khóa ngữ nghĩa chứng từ (`QUOTATION`, `PRO-FORMA`, `PURCHASE ORDER`, `ESTIMATE`, `DELIVERY ORDER`) kết hợp cờ kiểm duyệt ở Stage 7.
4. **Hỏi:** *Tại sao Guardrail rớt mạnh trên WildReceipt (`39.2%`) trong khi SROIE đạt `96.2%`?*
   * **Đáp:** Đo trên 50 đơn `dev` WildReceipt cho thấy 3 nguyên nhân rõ rệt: (1) hóa đơn Mỹ dùng chữ `TAX` thay vì `GST/VAT/SST`, (2) ảnh chụp thực tế bị nhiễu OCR chèn dấu cách vào giá tiền (`8 . 39`), và (3) một số ảnh bị mờ hoặc ngược chữ. Chúng em giữ nguyên số đo trung thực này thay vì giấu lỗi để phản ánh đúng thách thức Domain Shift.
5. **Hỏi:** *Bộ Test 200 đơn có bị rò rỉ dữ liệu không?*
   * **Đáp:** `0/200` đơn trùng tập `dev` cũ và `dev_100` mới (đã kiểm tra cả mã ID lẫn mã hash ảnh). Tuy nhiên kiểm toán tự động (`coverage_audit.py`) phát hiện có `22/80` đơn SROIE (`84/701` món) từng nằm trong `test v1` hồi giữa kỳ. Để trung thực tuyệt đối, chúng em báo cáo song song cả **toàn tập 701 món** lẫn **bản sạch 0% phơi nhiễm (617 món)** — kết quả giữ nguyên xu hướng (M5 `78.8%`, M4 `88.2%`, M2 SROIE sạch `97.8%`).
6. **Hỏi:** *Bộ nhớ tự học `learned_rules.json` có bị học nhầm từ chung chung (như `DOUBLE`, `SMALL`) làm hỏng hóa đơn sau không?*
   * **Đáp:** Không. Trong `categorizer.py`, ngoài việc lưu khớp nguyên cụm (`0.85`), cơ chế học từ khóa OOV (`0.70`) có **3 lớp bảo vệ**: (1) chặn danh sách từ chung chung (`GENERIC_TOKENS`), (2) chỉ kích hoạt khi từ điển chính trả về `Other`, và (3) nếu cùng 1 từ bị người dùng sửa sang 2 nhóm COICOP khác nhau, hệ thống tự động hủy từ khóa đó để tránh đoán sai (đã có 13 unit test kiểm chứng trong `test_learned_persistence.py`).
