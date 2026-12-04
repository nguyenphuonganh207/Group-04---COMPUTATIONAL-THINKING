# KẾ HOẠCH MỞ RỘNG, SO SÁNH MODEL & PHÂN CÔNG TASK FINAL (1 TUẦN: 30/11/2026 – 06/12/2026)

**Dự án:** Smart Receipt – Group 04 (Computational Thinking)  
**Ngày lập kế hoạch:** 30/11/2026  
**Nhân sự (6 thành viên):** Anh Khôi, Thư, Hà, Phương Anh, Hân, Nguyên  
**Phân vai đặc biệt:**
* **Tạo bộ Test 200 đơn đủ độ phủ & 35 mẫu Negative:** Anh Khôi (**Deadline cứng bàn giao bộ Test: `23:59 ngày mai – 01/12/2026`**)
* **Phụ trách Frontend (Web UI):** Hân (Dashboard & Reports) và Nguyên (Add/Review Receipt & Luồng test hóa đơn kép)
* **3 Người thuyết trình chính (Presenters):** Phương Anh (Phần 1), Hà (Phần 2), Hân (Phần 3)
* **Người trực máy bấm Slide & Demo (Operator):** Nguyên
* **So sánh 5 Model COICOP & Lưu Bộ nhớ Tự học bền vững:** Thư

---

## 1. Chẩn đoán 3 vấn đề thầy góp ý & Chiến lược giải quyết ở bài Final

### 1.1. Vì sao thầy chê "Tập test của nhóm chưa đủ độ phủ"?
Kiểm tra trực tiếp phân phối nhãn trong `data/benchmark/items_240_master_labeled.csv` (`split = test`, 80 dòng) và `assign_Thu_80.csv` (`split = test`, 26 dòng) cho thấy tập Test cũ bị khuyết độ phủ nghiêm trọng do lấy mẫu ngẫu nhiên thuần túy (`rng.shuffle`):
* **Khuyết 4/9 nhóm COICOP (Độ phủ nhãn chỉ đạt `5/9` nhóm = `55.6%`):**
  * Nhóm `01` (Thực phẩm: 27 mẫu), `11` (Nhà hàng: 26 mẫu) và `Other` (17 mẫu) chiếm tới **`70/80 = 87.5%`** toàn tập Test.
  * Nhóm `05` (Gia dụng: 5 mẫu), `09` (Văn phòng phẩm: 3 mẫu), `02` (Rượu bia: 2 mẫu) quá ít mẫu.
  * **4 nhóm hoàn toàn có `0` mẫu trong tập Test:** `03` (Quần áo & Giày dép = `0`), `06` (Y tế & Thuốc = `0`), `07` (Giao thông / Xăng / Đỗ xe = `0`), `13` (Chăm sóc cá nhân = `0`).
* **Giải pháp Final:** Anh Khôi xây dựng lại **Bộ Test 200 Hóa Đơn Phân Tầng (Stratified 200-Receipt Test Set)** từ 613 hóa đơn chưa từng dùng trong `raw/` (tuyệt đối không đụng vào tập `dev`), ép đủ **8 loại cửa hàng** và trích ra **`test_v2_stratified.csv` (~200 mặt hàng) phủ đủ 100% (`9/9` nhóm COICOP + `Other`)** cùng **3 tầng độ khó** (`Tier 1: Từ chuẩn`, `Tier 2: Lỗi OCR / Đa nghĩa 01 vs 11`, `Tier 3: Từ lạ OOV / Đa ngôn ngữ`).

### 1.2. Vì sao thầy cảnh báo "Guardrail 100% (8/8) là con số nguy hiểm"?
* **Overfitting trên cỡ mẫu nhỏ ($n = 8$):** Ở Tuần 1, Guardrail chỉ chặn được `6/8 (75%)`, để lọt `neg_07_menu_with_date_and_sst.txt` và `neg_08_statement_of_account.txt`. Sau đó trong `src/guardrail/checker.py` đã thêm regex `PROMO_DATE_RE` bắt đúng cụm chữ `"PROMOTION VALID ... TO"` của `neg_07` và đặt `REQUIRE_TOTAL = False`. Nếu gặp một tờ Menu khác ghi `"MENU UPDATED: 15/03/2018"` kèm `"6% SST"` và 3 dòng giá món ăn (không có dòng `TOTAL`), Guardrail vẫn chấm `5/8` và cho lọt lưới.
* **Khoảng tin cậy thống kê quá rộng:** Với $n = 8$, tỷ lệ `8/8 = 100%` có khoảng tin cậy 95% (Clopper–Pearson) từ **`63.1%` đến `100%`**.
* **Giải pháp Final:**
  1. Xóa bỏ hoàn toàn việc báo cáo `100% (8/8)` trên Slide Final. Giữ 8 mẫu cũ làm `Dev Negatives`.
  2. Mở rộng tập kiểm thử âm tính lên **35 mẫu Held-out Negatives phân tầng** (15 mẫu dễ, 12 mẫu trung bình, và **8 mẫu đối kháng khó – Adversarial Hard Negatives** như *Báo giá B2B / Quotation*, *Đơn đặt hàng / Pro-forma Invoice*, *Menu có ngày in & thuế SST*).
  3. Báo cáo tỷ lệ chặn thực tế (**`~90% – 92%`, ví dụ `32/35 = 91.4%`**), chủ động phân tích **3 ca Hard Negative bị lọt lưới (`8.6%`)** và trình bày **Bảng đánh đổi ngưỡng (Threshold Trade-off Table từ `3/8` đến `7/8`)** để chứng minh vì sao ngưỡng `5/8` là điểm cân bằng tối ưu giữa việc nhận hóa đơn thật (`~99%`) và chặn tài liệu giả (`~91.4%`).

### 1.3. Chứng minh tính năng "Ghi nhớ hành vi người dùng" trên Web bằng Cặp Hóa Đơn Kép (Hóa đơn 1 Dạy máy -> Hóa đơn 2 Test lại)
* **Vấn đề của Demo cũ:** Chỉ sửa món `HH ASAHI` trên đơn `X51005442361` rồi bấm "Chạy lại" trên chính tờ hóa đơn đó, chưa chứng minh được khả năng tự động áp dụng cho **hóa đơn mới trong tương lai**.
* **Giải pháp Final:** Đưa vào Web UI **Cặp hóa đơn thật khác mã, khác ngày mua, khác tổng tiền** từ kho SROIE để test chéo:
  * **Cặp Demo 1 (Mr. D.I.Y. – Mua cách nhau 1 tháng, khớp chính xác tên chuẩn hóa):**
    * **Bước 1 (Hóa đơn dạy máy):** Mở đơn `X51005757346` (`MR. D.I.Y.`, ngày **`23/03/2018`**, tổng **`RM 26.10`**, trạng thái `OK 8/8`). Món ổ cắm `DOUBLE EXT BOX 10Y 40/016 CBD4110 *S` đang bị `⚠️ Other (0.00)`. Người dùng đổi sang **`🛋️ [05] Gia dụng & Ngũ kim`** $\rightarrow$ hệ thống lưu bền vững vào `learned_rules.json`.
    * **Bước 2 (Hóa đơn MỚI để test lại sau khi ghi nhớ):** Bấm nút chuyển nhanh sang đơn `X51007103641` (`MR. D.I.Y.`, ngày **`19/04/2018`**, tổng **`RM 34.80`**, gồm 5 món hàng, trạng thái `OK 8/8`). Ngay khi mở lên, dòng `DOUBLE EXT BOX...` trên tờ hóa đơn mới này **tự động hiện huy hiệu tím `🧠 Bộ nhớ tự học (0.85) -> [05]`**, tỷ lệ `Other = 0%`!
  * **Cặp Demo 2 (Nhà hàng / Học từ khóa đặc trưng OOV như `ASAHI` hoặc `TALAPIA`):**
    * Nâng cấp hàm `learn_correction()` của Thư để ngoài việc nhớ nguyên chuỗi tên hàng còn trích xuất luôn từ khóa OOV đặc trưng ($\ge 4$ chữ cái, chưa có trong từ điển như `ASAHI`, `TALAPIA`). Khi sửa `HH ASAHI 1+1/2 SR` $\rightarrow$ `02` (hoặc `TALAPIA - DEEP FRIED` $\rightarrow$ `11` ở đơn `X51006335314`), mở tiếp tờ hóa đơn thứ 2 (`X51008042787` có món `BBQ TALAPIA` hoặc đơn quán bar có `ASAHI`) máy sẽ tự động nhận diện đúng nhóm với độ tin cậy `0.85`.

---

## 2. Thiết kế Bộ Test 200 Hóa Đơn Phân Tầng & Bảng So Sánh 5 Model

### 2.1. Cấu trúc Bộ Test 200 Hóa Đơn Phân Tầng (Giao Anh Khôi)

| Nhóm cửa hàng / Ngành hàng trong 200 hóa đơn Test | Số hóa đơn Test | Nhóm COICOP chính được phủ | Khắc phục điểm mù nào của bộ 80 đơn cũ? |
| :--- | :---: | :---: | :--- |
| **1. Nhà hàng, Quán ăn, Cafe, Trà sữa** | **45 đơn** | `11` (Nhà hàng & Quán ăn) | Kiểm tra phân biệt món ăn tại quán (`11`) vs. thực phẩm mua về (`01`). |
| **2. Siêu thị, Tạp hóa, Tiệm bánh (Bakery)** | **45 đơn** | `01` (Thực phẩm mua về) | Kiểm tra từ chuẩn tiếng Anh lẫn tên bánh/món địa phương (`TAU SAR PNEAH`). |
| **3. Ngũ kim, Gia dụng, Mr.DIY, Điện nước** | **30 đơn** | `05` (Gia dụng / DIY) | Kiểm tra hóa đơn nhiều mã hàng/quy cách tách 2 dòng (`11" DRILL BIT SET`). |
| **4. Nhà sách, Văn phòng phẩm, In ấn** | **25 đơn** | `09` (Văn phòng phẩm / Giải trí) | Kiểm tra phá thế hòa (Majority Vote) trên hóa đơn nhà sách (`POPULAR`). |
| **5. Nhà thuốc, Phòng khám, Cửa hàng Y tế** | **15 đơn** | `06` (Y tế / Thuốc) | **Bộ 80 đơn cũ có `0` mẫu nhóm `06` $\rightarrow$ Bộ mới có $\ge 15$ mẫu!** |
| **6. Trạm xăng (Petron/Shell) & Bãi đỗ xe** | **15 đơn** | `07` (Giao thông / Xăng / Parking) | **Bộ 80 đơn cũ có `0` mẫu nhóm `07` $\rightarrow$ Bộ mới có $\ge 15$ mẫu!** |
| **7. Quán Bar, Pub, Cửa hàng Rượu bia** | **13 đơn** | `02` (Rượu bia & Thuốc lá) | Tăng từ 2 mẫu cũ lên $\ge 13$ mẫu (`TIGER BUCKET`, `GUINNESS`, `ASAHI`). |
| **8. May mặc, Giày dép & Chăm sóc cá nhân** | **12 đơn** | `03` (Quần áo) & `13` (Chăm sóc cá nhân) | **Bộ 80 đơn cũ có `0` mẫu nhóm `03` và `13` $\rightarrow$ Bộ mới phủ đủ 100%!** |
| **TỔNG CỘNG TẬP TEST MỚI** | **200 Hóa đơn** | **Phủ đủ `9/9` nhóm COICOP (`100%`)** | **Không còn bất kỳ nhóm COICOP nào bị `0` mẫu** |

### 2.2. Kịch bản So sánh 5 Mô hình Phân loại COICOP (Giao Thư)

| Ký hiệu | Mô hình / Cấu hình so sánh | Bản chất kỹ thuật | Điểm nhấn phân tích trong Báo cáo & Slide Final |
| :--- | :--- | :--- | :--- |
| **M1** *(Baseline)* | **Static Keyword Rule v1** | Chỉ khớp từ khóa tĩnh, tắt ngữ cảnh `store`, tắt Fuzzy OCR và tắt Majority Vote. | Nhanh (`< 0.1 ms`), nhưng nhầm nặng giữa `01` (Siêu thị) và `11` (Nhà hàng), gãy khi gặp lỗi OCR 1 ký tự (`PARACETAM0L`). |
| **M2** *(Rule v7)* | **Context-Aware Rule + Fuzzy OCR + Majority Vote** | Bản `categorizer.py` hiện tại với `THRESHOLD = 0.6`. | Chứng minh tác dụng của Ablation Study: đạt độ chính xác cao ở Tier 1 & Tier 2, chạy offline `< 0.5 ms`, nhưng bó tay trước từ ngoài từ điển (Tier 3 OOV $\rightarrow$ rơi vào `Other`). |
| **M3** *(Classical ML)* | **TF-IDF (Word + Char N-gram) + Logistic Regression** | `TfidfVectorizer(analyzer="char_wb", ngram_range=(3,5))` + `LogisticRegression` huấn luyện trên `dev`, dùng xác suất `max(predict_proba) >= 0.6`. | Có xác suất thống kê thực sự $P(y \mid x)$ thay cho điểm heuristic rời rạc. Tuy nhiên trên tập train nhỏ bị lệch nhãn, ML có **Macro-F1 thấp ở các nhóm hiếm (`03, 06, 07, 13`)**. |
| **M4** *(Pure LLM)* | **Zero-shot Gemini LLM cho 100% mặt hàng** | Gửi 100% mặt hàng qua `gemini-2.5-flash` (`llm_fallback.py`), bỏ qua bộ luật. | Hiểu tốt từ OOV đa ngôn ngữ (Tier 3), nhưng độ trễ cao (`~500 ms/món`), tốn 100% quota API và phụ thuộc mạng. |
| **M5** *(Proposed Hybrid)* | **Hybrid Rule (M2) + Cached Gemini Fallback + Auto-Learn Memory** | Luật M2 xử lý trước ~85% món dễ; **chỉ các món rơi vào `Other` (~15%) mới gọi Gemini LLM**, kết hợp bộ nhớ `learned_rules.json`. | **Kiến trúc tối ưu nhất (Pareto Frontier):** Đạt **Macro-F1 cao nhất trên cả 9/9 nhóm COICOP**, kéo tỷ lệ `Other` xuống `< 8%` mà tiết kiệm ~85% số lượt gọi API! |

---

## 3. Bảng Tổng Quan Phân Công & Deadline 6 Thành Viên (30/11/2026 – 06/12/2026)

| Thành viên | Vai trò Final | Mã Task | Đầu việc chính | File phụ trách | Deadline cứng |
| :--- | :--- | :---: | :--- | :--- | :---: |
| **1. Anh Khôi** | **Data Coverage & Store Extractor** | `F-01` | • Tạo bộ **200 hóa đơn Test phân tầng** + **`test_v2_stratified.csv` (~200 món đủ 9/9 nhóm COICOP & 3 tầng độ khó)**.<br>• Nâng bộ `negative_samples` từ 8 lên **35 mẫu** (có 8 mẫu Hard Negatives như Quotation).<br>• Ghép tên cửa hàng 2 dòng trong `extractor.py`. | `scripts/make_stratified_test.py`<br>`data/benchmark/test_v2_stratified.csv`<br>`data/negative_samples/`<br>`src/header_footer/extractor.py` | **Bộ Test:** `23:59 Thứ Ba (01/12)`<br>**Extractor:** `23:59 Thứ Tư (02/12)` |
| **2. Thư** | **Model Comparison & Persistent Memory** | `F-02` | • Lưu `LEARNED_RULES` xuống `learned_rules.json` + học từ khóa OOV xuyên hóa đơn.<br>• Code & chạy so sánh **5 Mô hình (`M1 -> M5`)** trên bộ Test 200 đơn của anh Khôi; xuất bảng Macro-F1 9 nhóm & biểu đồ quét ngưỡng `THRESHOLD`. | `scripts/compare_models.py`<br>`src/categorizer/categorizer.py`<br>`src/categorizer/llm_fallback.py`<br>`results/categorizer/` | **Code khung:** `23:59 Thứ Ba (01/12)`<br>**Số liệu Test:** `23:59 Thứ Tư (02/12)` |
| **3. Hà** | **Hybrid Item Parser & 🎤 Thuyết trình 2** | `F-03` | • Lọc dòng giảm giá/nhiễu trong `parser.py`.<br>• Chạy so sánh **Rule Parser vs. Hybrid LLM Parser** trên 200 đơn Test để giảm tỷ lệ `NEEDS_REVIEW`.<br>• **Thuyết trình Phần 2:** Kiến trúc Hybrid & Dẫn dắt Live Demo trên Web. | `src/item_parser/parser.py`<br>`src/item_parser/llm_parser.py`<br>`src/item_parser/evaluation.py` | **Số liệu Test:** `23:59 Thứ Tư (02/12)`<br>**Kịch bản nói:** `23:59 Thứ Sáu (04/12)` |
| **4. Phương Anh** | **Backend API, `pytest` & 🎤 Thuyết trình 1** | `F-04` | • Mở API chọn `model_mode` (`rule / ml / hybrid_llm`), API Export CSV & nạp sẵn **Cặp hóa đơn Demo Tự học (Bước 1 & Bước 2)**.<br>• Chốt `pytest` 100% PASS.<br>• **Thuyết trình Phần 1:** Bài toán, Pipeline 7 bước & Mở rộng độ phủ Tập Test 200 đơn. | `src/pipeline/pipeline.py`<br>`backend/app/AddNewReceipt/receipts_router.py`<br>`backend/app/main.py` | **API Backend:** `23:59 Thứ Tư (02/12)`<br>**Chốt pytest & Lời thoại:** `23:59 Thứ Sáu (04/12)` |
| **5. Hân** | **💻 Frontend 1 (Reports), Eval & 🎤 Thuyết trình 3** | `F-05` | • **Frontend (`ReportsPage`, `DashboardPage`):** Biểu đồ độ phủ 9/9 nhóm COICOP, Bảng so sánh 5 Model, Bảng ngưỡng Guardrail & nút `Export CSV`.<br>• Chạy `evaluate.py` trên 200 đơn Test & hoàn thiện Slide Final.<br>• **Thuyết trình Phần 3:** Phân tích kết quả 5 Model, Guardrail Trade-off & Kết luận. | `frontend/src/pages/ReportsPage.jsx`<br>`frontend/src/pages/DashboardPage.jsx`<br>`backend/app/static/index.html`<br>`eval/evaluate.py` | **Frontend UI:** `23:59 Thứ Năm (03/12)`<br>**Slide & Lời thoại:** `23:59 Thứ Sáu (04/12)` |
| **6. Nguyên** | **💻 Frontend 2 (Add Receipt), Guardrail & 🖥️ Trực máy** | `F-06` | • Đo bảng đánh đổi ngưỡng Guardrail (`3/8 -> 7/8`) trên 200 đơn Test + 35 mẫu Negative (`~91%`).<br>• **Frontend (`AddReceiptPage`):** Công tắc chọn Model, huy hiệu nguồn dự đoán & nút chuyển nhanh **Hóa đơn #1 -> Hóa đơn #2 kiểm chứng Tự học**.<br>• **Trực máy (Operator):** Bấm Slide & Demo Web khớp với Phương Anh, Hà, Hân. | `frontend/src/AddNewReceipt/AddReceiptPage.jsx`<br>`frontend/src/pages/AllReceiptsPage.jsx`<br>`backend/app/static/index.html`<br>`scripts/evaluate_guardrail_w02.py` | **Số liệu Guardrail:** `23:59 Thứ Tư (02/12)`<br>**Frontend UI:** `23:59 Thứ Năm (03/12)`<br>**Tập bấm máy:** `21:00 Thứ Bảy (05/12)` |

---

## 4. Chi Tiết Checklist Công Việc Cho Từng Thành Viên

### 4.1. Anh Khôi (`F-01` – Bộ Test 200 Đơn Đủ Độ Phủ, 35 Mẫu Negative & Store Extractor)
* **⏰ Mốc 1 — `23:59 Ngày mai, Thứ Ba (01/12/2026)` (QUAN TRỌNG NHẤT):**
  * [ ] Chạy script chọn **200 hóa đơn Test phân tầng** từ 613 hóa đơn chưa dùng trong `raw/` theo đúng tỷ lệ 8 nhóm cửa hàng ở Mục 2.1. Cập nhật file chia tập dữ liệu và `ground_truth.json`.
  * [ ] Xuất file `data/benchmark/test_v2_stratified.csv` (~200 mặt hàng trích từ 200 hóa đơn Test) đảm bảo đủ **9/9 nhóm COICOP (`01, 02, 03, 05, 06, 07, 09, 11, 13`) + `Other`**, mỗi nhóm hiếm có ít nhất 10–15 mặt hàng thật và gán cột `difficulty_tier` (`Tier 1`, `Tier 2`, `Tier 3`).
  * [ ] Bổ sung thêm 27 mẫu vào `data/negative_samples/` (nâng tổng số từ 8 lên **35 mẫu âm tính**), trong đó có 8 mẫu *Adversarial Hard Negatives* (Báo giá B2B có cột giá và tổng tiền, Đơn đặt hàng Pro-forma Invoice, Menu nhà hàng có ngày in và dòng thuế SST).
* **⏰ Mốc 2 — `23:59 Thứ Tư (02/12/2026)`:**
  * [ ] Nâng cấp hàm trích xuất tên cửa hàng trong `src/header_footer/extractor.py` (ghép dòng tên thương hiệu với dòng hậu tố `SDN BHD / ENTERPRISE` bị ngắt xuống dòng dưới) để nâng độ chính xác `store` lên `> 80%`.

### 4.2. Thư (`F-02` – So Sánh 5 Model COICOP & Lưu Bộ Nhớ Tự Học Xuyên Hóa Đơn)
* **⏰ Mốc 1 — `23:59 Ngày mai, Thứ Ba (01/12/2026)`:**
  * [ ] Sửa `src/categorizer/categorizer.py`:
    1. Tự động lưu và đọc `LEARNED_RULES` từ file `results/categorizer/learned_rules.json` (bền vững qua các lần khởi động lại server).
    2. Khi gọi `learn_correction(item_name, category)`, ngoài việc lưu chuỗi chuẩn hóa `normalize_name(item_name)`, tự động lưu thêm các từ khóa đặc trưng OOV ($\ge 4$ chữ cái, chưa nằm trong từ điển `KEYWORDS`, ví dụ `ASAHI`, `TALAPIA`, `CBD4110`) để hóa đơn mới có tên món biến thể vẫn tự nhận diện được với `confidence = 0.85`.
  * [ ] Viết xong script `scripts/compare_models.py` gồm đủ 5 mô hình `M1`, `M2`, `M3 (TF-IDF + LogisticRegression)`, `M4 (Pure Gemini)`, `M5 (Hybrid Rule + Gemini Fallback)`.
* **⏰ Mốc 2 — `23:59 Thứ Tư (02/12/2026)`:**
  * [ ] Chạy `scripts/compare_models.py` trên bộ `test_v2_stratified.csv` của anh Khôi.
  * [ ] Xuất bảng kết quả JSON/Markdown gồm: **Overall Accuracy**, **Known Accuracy**, **Macro-F1 trên 9 nhóm COICOP**, **Accuracy theo 3 tầng độ khó (`Tier 1 / 2 / 3`)**, **Tỷ lệ `Other`**, **Tỷ lệ gọi API (%)**, **Latency (ms/item)** và **Đồ thị quét ngưỡng `THRESHOLD` từ `0.3` đến `0.9`**. Bàn giao cho Hân và Phương Anh.

### 4.3. Hà (`F-03` – So Sánh Rule vs. Hybrid Item Parser & Thuyết Trình Phần 2)
* **⏰ Mốc 1 — `23:59 Ngày mai, Thứ Ba (01/12/2026)`:**
  * [ ] Rà soát `src/item_parser/parser.py`, lọc sạch các dòng chiết khấu/mã số phụ để không bị lọt xuống bước phân loại COICOP làm tăng tỷ lệ `Other`.
* **⏰ Mốc 2 — `23:59 Thứ Tư (02/12/2026)`:**
  * [ ] Chạy đánh giá so sánh **Rule Item Parser** vs. **Hybrid LLM Item Parser** (`src/item_parser/llm_parser.py`) trên 200 hóa đơn Test mới của anh Khôi. Ghi nhận số hóa đơn được cứu từ `NEEDS_REVIEW` sang `OK` và bàn giao bảng số liệu cho Hân.
* **⏰ Mốc 3 — `23:59 Thứ Sáu (04/12/2026)`:**
  * [ ] Hoàn thành lời thoại **Thuyết trình Phần 2 (1 phút 45 giây)** và tập khớp thao tác Live Demo trên Web cùng Nguyên.

### 4.4. Phương Anh (`F-04` – Backend API, Bộ Hóa Đơn Demo Kép, `pytest` & Thuyết Trình Phần 1)
* **⏰ Mốc 1 — `23:59 Thứ Tư (02/12/2026)`:**
  * [ ] Nâng cấp API trong `backend/app/AddNewReceipt/receipts_router.py` và `src/pipeline/pipeline.py`:
    1. Nhận tham số `model_mode` (`"rule"`, `"ml"`, `"hybrid_llm"`) và trả về trường `model_source` cho từng dòng mặt hàng (`"rule"`, `"ml"`, `"llm"`, `"memory"`, `"user"`).
    2. Mở API xuất file CSV hàng loạt (`/api/receipts/export-csv`) và API lấy dữ liệu bảng so sánh 5 Model (`/api/benchmark/models`).
    3. Đưa bộ **5 hóa đơn mẫu tiêu biểu** vào danh sách chọn nhanh của Web để phục vụ Demo:
       * `neg_01_restaurant_menu` (Test Guardrail chặn mẫu giả `REJECTED 3/8`).
       * `X51005442361 – TIME LESS KITCHENETTE` (Test 3 vùng màu OCR + Đổi Model `Rule` vs. `Hybrid Gemini AI` trên món `HH ASAHI`).
       * `[Bước 1 - Dạy máy] X51005757346 – MR. D.I.Y. (Ngày 23/03/2018, RM 26.10)` (Có món `DOUBLE EXT BOX...` là `Other` để người dùng sửa thành `05`).
       * `[Bước 2 - Test lại trên đơn mới] X51007103641 – MR. D.I.Y. (Ngày 19/04/2018, RM 34.80)` (Hóa đơn mua 1 tháng sau để kiểm chứng máy tự động gán `05` với huy hiệu `🧠 Bộ nhớ tự học 0.85`).
       * 1 hóa đơn bị lỗi số học in sai trên bill để minh họa cờ vàng `NEEDS_REVIEW`.
* **⏰ Mốc 2 — `23:59 Thứ Sáu (04/12/2026)`:**
  * [ ] Chạy `pytest` toàn bộ repo đảm bảo 100% PASS.
  * [ ] Hoàn thành lời thoại **Thuyết trình Phần 1 (1 phút 30 giây)**.

### 4.5. Hân (`F-05` – Frontend Dashboard/Reports, Chạy Eval 200 Đơn & Thuyết Trình Phần 3)
* **⏰ Mốc 1 — `12:00 Trưa Thứ Năm (03/12/2026)`:**
  * [ ] Chạy `eval/evaluate.py` trên bộ 200 hóa đơn Test mới của anh Khôi, xuất báo cáo `eval_summary_test.md` mới.
* **⏰ Mốc 2 — `23:59 Thứ Năm (03/12/2026)`:**
  * [ ] Hoàn thành nâng cấp **Frontend** ở `frontend/src/pages/ReportsPage.jsx`, `DashboardPage.jsx` và `backend/app/static/index.html`:
    1. Thêm khu vực hiển thị **Biểu đồ Độ phủ 9/9 nhóm COICOP trên 200 hóa đơn Test** (đối chiếu trực quan với bộ 80 đơn cũ bị khuyết 4 nhóm).
    2. Thêm **Bảng so sánh 5 Mô hình (`M1 -> M5`)** và **Bảng đánh đổi ngưỡng Guardrail (`3/8 -> 7/8`)**.
    3. Thêm nút **`📥 Xuất báo cáo CSV (Batch Export)`**.
* **⏰ Mốc 3 — `23:59 Thứ Sáu (04/12/2026)`:**
  * [ ] Cập nhật toàn bộ Slide Final với bộ số liệu 200 đơn Test, 35 mẫu Negative và bảng so sánh 5 Model.
  * [ ] Hoàn thành lời thoại **Thuyết trình Phần 3 (1 phút 30 giây)**.

### 4.6. Nguyên (`F-06` – Frontend Add/Review Receipt, Đo Ngưỡng Guardrail & Operator Trực Máy)
* **⏰ Mốc 1 — `23:59 Thứ Tư (02/12/2026)`:**
  * [ ] Chạy `scripts/evaluate_guardrail_w02.py` trên **200 hóa đơn Test + 35 mẫu Negative mới** của anh Khôi qua các ngưỡng `3/8, 4/8, 5/8, 6/8, 7/8`.
  * [ ] Xuất bảng đánh đổi Recall (hóa đơn thật) vs. Specificity (chặn mẫu giả) và danh sách các mẫu *Hard Negative* bị lọt ở ngưỡng `5/8` (tỷ lệ chặn thực tế `~90%–92%`) gửi cho Hân.
* **⏰ Mốc 2 — `23:59 Thứ Năm (03/12/2026)`:**
  * [ ] Hoàn thành nâng cấp **Frontend** ở `frontend/src/AddNewReceipt/AddReceiptPage.jsx`, `AllReceiptsPage.jsx` và `backend/app/static/index.html`:
    1. Thêm công tắc chọn chế độ Model ngay trên khung Review: **`⚡ Luật v7 (Offline)`** | **`📊 Học máy TF-IDF (ML)`** | **`🤖 Hybrid Luật + Gemini AI`**.
    2. Hiển thị huy hiệu (badge) phân biệt rõ nguồn dự đoán trên từng dòng hàng: `📏 Luật (0.90)`, `📊 TF-IDF ML (0.76)`, `🤖 Gemini AI (0.80)`, `🧠 Tự học từ đơn trước (0.85)`, `👤 Người dùng sửa (1.00)`.
    3. Ngay khi người dùng sửa nhãn một món `Other` trên **Hóa đơn Bước 1 (`X51005757346`)**, hiển thị nút bấm nổi bật **`➡️ Mở tiếp Hóa đơn #2 (X51007103641 - Ngày 19/04/2018) để kiểm chứng Tự học`** kèm thông báo *"Đã lưu bền vững vào `learned_rules.json`"* để demo mượt trong 1 cú click.
* **⏰ Mốc 3 — `21:00 Thứ Bảy (05/12/2026)`:**
  * [ ] Tập bấm máy tính (Operator) phối hợp nhuần nhuyễn với 3 bạn thuyết trình (**Phương Anh – Hà – Hân**).

---

## 5. Phân Chia Kịch Bản Thuyết Trình 5 Phút (Phương Anh – Hà – Hân + Operator Nguyên)

| Thời gian | Người thuyết trình | Nội dung cốt lõi trên Slide / Màn hình | Thao tác của Nguyên (Operator trực máy) |
| :---: | :--- | :--- | :--- |
| **0:00 – 1:30**<br>*(90 giây)* | **1. Phương Anh** | • **Bài toán & Pipeline 7 bước:** Tóm tắt 4 vấn đề của OCR thô, chuẩn tiền xu nguyên (`int cents`) và kiểm tra số học.<br>• **Khắc phục triệt để Độ phủ Tập Test & Guardrail:** Trình bày việc nâng cấp từ 80 đơn (khuyết 4 nhóm COICOP) lên **200 hóa đơn Test phân tầng phủ 100% (`9/9` nhóm COICOP, 8 loại cửa hàng)** và nâng tập Negative từ 8 lên **35 mẫu (gồm cả Hard Negatives như Quotation)**. | Mở **Slide 1 -> Slide 2 (Sơ đồ Pipeline 7 bước & Biểu đồ đối chiếu Độ phủ Tập Test Cũ vs. Mới)**. |
| **1:30 – 3:15**<br>*(105 giây)* | **2. Hà** | • **Kiến trúc Hybrid (Rule + ML + LLM Fallback) & Bộ nhớ bền vững:** Giải thích cách kết hợp Luật với `llm_parser` (giảm `NEEDS_REVIEW`) và `llm_fallback` + `learned_rules.json`.<br>• **Dẫn dắt Live Demo trên Web:**<br>  1. Chặn mẫu giả `neg_01` (`REJECTED 3/8`).<br>  2. Mở **Hóa đơn #1 (`X51005757346` – ngày 23/03/2018)**, sửa món `DOUBLE EXT BOX` từ `Other` sang `05` (bảo toàn tổng tiền & lưu vào `learned_rules.json`).<br>  3. Bấm mở **Hóa đơn #2 MỚI (`X51007103641` – ngày 19/04/2018)** $\rightarrow$ chứng minh máy tự động nhận diện món đó với huy hiệu tím **`🧠 Tự học từ đơn trước (0.85)`**!<br>  4. Gạt công tắc sang **`🤖 Hybrid Gemini AI`** để xem AI tự phân loại món OOV (`HH ASAHI` $\rightarrow$ `02`). | Chuyển sang **Slide 3** (25s) $\rightarrow$ `Ctrl + Tab` sang **Web App**: chạy mẫu `neg_01` $\rightarrow$ Mở **Đơn #1** sửa nhãn $\rightarrow$ Bấm nút chuyển nhanh sang **Đơn #2** kiểm chứng tự học $\rightarrow$ Bật nút **Hybrid Gemini AI**. |
| **3:15 – 4:45**<br>*(90 giây)* | **3. Hân** | • **Kết quả So sánh 5 Mô hình & Bảng đánh đổi Ngưỡng Guardrail trên 200 đơn Test:**<br>  1. Phân tích bảng **Guardrail Trade-off (`3/8 -> 7/8`)**: ở ngưỡng `5/8` nhận `~99%` đơn thật, chặn `~91.4% (32/35)` mẫu giả và giải thích 3 ca Quotation đối kháng.<br>  2. Phân tích bảng **So sánh 5 Model (`M1 -> M5`)**: chỉ ra vì sao **Classical ML (M3)** có xác suất thật nhưng thua ở nhóm hiếm (`03, 06, 07, 13`), **Rule (M2)** thua ở từ OOV (Tier 3), còn **Hybrid (M5)** đạt **Macro-F1 cao nhất trên cả 9/9 nhóm** mà chỉ tốn ~15% lượt gọi API.<br>• Chốt kết luận tại **Slide 5 (Executive Summary)**. | Mở nhanh tab **📊 Reports / Model Comparison trên Web** (15s) $\rightarrow$ `Ctrl + Tab` về **Slide 4 (Bảng so sánh 5 Model & Đồ thị Threshold)** $\rightarrow$ **Slide 5 (Executive Summary treo suốt lúc Q&A)**. |
