# Báo cáo So sánh 5 Mô hình COICOP & Bàn giao Final (Task F-02 – Thư)

**Dự án:** Smart Receipt – Group 04 (Computational Thinking)  
**Cập nhật:** 04/12/2026  
**Bộ dữ liệu kiểm thử:** `hand_labelled_test_200.csv` (**200 hóa đơn / 701 món có nhãn** = 80 đơn SROIE Malaysia + 120 đơn WildReceipt Mỹ do Phương Anh & Hà xây dựng), **phủ 100% (`9/9`) nhóm COICOP 2018 Level 1** (kèm 1 món mã `08` ngoài phạm vi 9 nhóm).  
**Model AI sử dụng cho M4 & M5:** `gemini-3.5-flash-lite` (đã cache toàn bộ kết quả vào `results/categorizer/llm_cache.json`).

---

## 1. Bảng So sánh 5 Mô hình trên Bộ Test 200 Hóa đơn Đa miền (`701` món)

| Mô hình | Accuracy (`701` món) | Known Acc (`665` món) | Tỷ lệ `Other` *(mục tiêu `< 15%`)* | Macro-F1 *(9 nhóm COICOP)* | SROIE *(Malaysia, 220 món)* | WildReceipt *(Mỹ, 481 món)* | Tỷ lệ gửi Gemini API |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **M1 – Rule thô** *(khớp nguyên từ)* | `30.0%` (`210/701`) | `26.2%` | `70.6%` (`495`) | `0.361` *(gộp `08`: `0.325`)* | `74.1%` *(Other `18.2%`)* | `9.8%` *(Other `94.6%`)* | `0%` (`0`) |
| **M2 – Rule v7** *(ngữ cảnh + fuzzy OCR)* | `46.6%` (`327/701`) | `43.9%` | `45.2%` (`317`) | `0.492` *(gộp `08`: `0.442`)* | **`97.7%`** *(Other `4.1%`)* | `23.3%` *(Other `64.0%`)* | `0%` (`0`) |
| **M3 – Classical ML** *(TF-IDF + LogReg, train 323 món dev)* | `20.8%` (`146/701`) | `17.1%` | `81.6%` (`572`) | `0.227` *(gộp `08`: `0.204`)* | `49.1%` *(Other `45.9%`)* | `7.9%` *(Other `97.9%`)* | `0%` (`0`) |
| **M4 – Agent thuần** *(Gemini `100%` mặt hàng)* | **`88.4%`** (`620/701`) | **`89.5%`** | **`7.8%`** (`55` – ĐẠT) | **`0.891`** *(gộp `08`: `0.802`)* | `87.7%` *(Other `3.2%`)* | **`88.8%`** *(Other `10.0%`)* | `100%` (`701/701`) |
| **M5 – Hybrid đóng băng** *(Rule v7 `0.60` + Gemini cho `Other`)* | **`79.0%`** (`554/701`) | **`79.7%`** | **`6.8%`** (`48` – ĐẠT) | **`0.802`** *(gộp `08`: `0.722`)* | **`95.0%`** *(Other **`0.9%`**)* | **`71.7%`** *(Other **`9.6%`**)* | **`45.2%`** (`317/701`, tiết kiệm **`54.8%`**) |

> **Kiểm chứng chống rò rỉ (Bản sạch 178 hóa đơn / `617` món, loại 22 đơn SROIE từng phơi nhiễm ở `test v1`):**
> - M1: `24.5%` | M2: `39.7%` *(riêng 136 món SROIE sạch: **`97.8%`**)* | M3: `18.6%` | **M4: `88.2%` (`544/617`)** | **M5: `76.5%` (`472/617`, `Other = 7.8%`, riêng SROIE sạch đạt `93.4%` > M4 `86.0%`)**.
> - Xu hướng trên bản 0% rò rỉ khớp hoàn toàn với bảng toàn tập 701 món!

---

## 2. F1-Score theo từng nhóm trên đủ `9/9` nhóm COICOP

| Mã nhóm COICOP | Support (`701` món) | M1 Rule thô | M2 Rule v7 | M3 TF-IDF ML | M5 Hybrid (`0.60`) | M4 Agent thuần |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `01` Thực phẩm & Đồ uống mua về | 162 | 0.33 | 0.48 | 0.26 | **0.79** | **0.91** |
| `02` Rượu bia & Thuốc lá | 48 | 0.12 | 0.25 | **0.00** | **0.83** | **0.87** |
| `03` Quần áo & Giày dép | 35 | 0.37 | 0.40 | **0.00** | **0.84** | **0.84** |
| `05` Gia dụng & Ngũ kim | 71 | 0.81 | 0.77 | 0.55 | **0.83** | **0.89** |
| `06` Y tế & Thuốc | 14 | 0.44 | 0.50 | 0.35 | **0.89** | **1.00** |
| `07` Giao thông (Xăng / Đỗ xe) | 11 | 0.00 | 0.53 | 0.31 | **0.78** | **0.78** |
| `09` Văn phòng phẩm & Giải trí | 34 | 0.68 | 0.68 | 0.26 | **0.79** | **0.94** |
| `11` Nhà hàng & Quán ăn | 267 | 0.33 | 0.60 | 0.31 | **0.80** | **0.92** |
| `13` Chăm sóc cá nhân | 22 | 0.17 | 0.21 | **0.00** | **0.65** | **0.86** |
| **Trung bình 9/9 nhóm (Macro-F1)** | **664** | **0.361** | **0.492** | **0.227** | **0.802** | **0.891** |

---

## 3. Phân tích Kỹ thuật Đắt giá cho Slide Final & Q&A

1. **Tại sao Classical ML (M3) thua toàn diện (`20.8%`, `F1 = 0.00` ở `02, 03, 13`)?**
   - Tập huấn luyện `dev` chỉ có 323 món và bị mất cân bằng nặng (nhóm `03` có `0` mẫu trong `dev`, nhóm `02` có `4` mẫu). Khi đổi sang hóa đơn Mỹ (`WildReceipt`), xác suất của Logistic Regression rớt dưới `0.60`, đẩy `97.9%` sang `Other`. Dù bỏ ngưỡng (chỉ lấy argmax), M3 cũng chỉ đạt `42.7%`.
2. **Tại sao Rule v7 (M2) rất mạnh trong miền (`97.7%` SROIE) nhưng gãy khi đổi miền (`23.3%` WildReceipt)?**
   - Trong miền SROIE (kể cả 136 món sạch chưa lộ: `97.8%`, `Other = 5.9%`), M2 chạy trong `0.15 ms`, miễn phí và chính xác hơn cả Agent thuần M4 (`87.7%`).
   - Nhưng sang hóa đơn Mỹ (`WildReceipt`), từ vựng hoàn toàn mới (`SWIMWEAR`, `JUNIORS`, `METANKTOP`, `PS4-KNACK`) khiến `64.0%` rơi vào `Other`, đồng thời luật khớp từ ghép `0.65` gây sai chéo miền (`NAILCOLOR` nhóm `13` trúng chữ `NAIL` nhóm `05`; `CLIPPER` nhóm `13` trúng `CLIP` nhóm `09`).
3. **Phân tích lỗi sau đánh giá (Post-hoc Error Analysis — *không dùng làm số chính thức để giữ kỷ luật held-out*):**
   - Nguyên nhân duy nhất khiến **M5 (`79.0%`)** thấp hơn **M4 (`88.4%`)** trên WildReceipt là vì ở ngưỡng đóng băng `0.60`, M5 vẫn tin các khớp từ ghép yếu (`0.65–0.75`) của Luật thay vì gửi chúng sang Gemini.
   - Khi thử nâng ngưỡng tin Luật trong kiến trúc Hybrid (chỉ tin Luật khi khớp nguyên từ rõ ràng `>= 0.85`, còn lại đẩy sang Gemini):

| Cổng tin Luật trong Hybrid *(Post-hoc)* | Overall Accuracy (`701` món) | SROIE *(220)* | WildReceipt *(481)* | Tỷ lệ `Other` | Tỷ lệ gửi Gemini API |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `gate = 0.60` *(M5 đã đóng băng)* | `79.0%` (`554/701`) | **`95.0%`** | `71.7%` | `6.8%` | **`45.2%`** *(tiết kiệm `54.8%`)* |
| `gate = 0.70` *(chặn khớp từ ghép `0.65`)* | `87.3%` (`612/701`) | **`95.0%`** | `83.8%` | `7.0%` | `58.8%` *(tiết kiệm `41.2%`)* |
| `gate = 0.85` *(chỉ tin khớp nguyên từ `0.90`)* | **`89.6%` (`628/701`)** *(**vượt M4 `88.4%`**!)* | **`94.5%`** | **`87.3%`** | **`7.3%`** | **`66.5%`** *(vẫn tiết kiệm `33.5%`)* |

   $\rightarrow$ **Kết luận khoa học sắc bén:** **Hybrid có cổng lọc chặt (`gate = 0.85`) vượt qua cả Agent thuần (`89.6% > 88.4%`)** nhờ giữ được độ chính xác vượt trội của Luật trong miền (`94.5%` vs `87.7%` trên SROIE), tận dụng hiểu biết ngữ nghĩa của LLM ngoài miền (`87.3%` trên WildReceipt), mà vẫn giảm được **1/3 đến hơn 1/2 chi phí gọi API**!

---

## 4. Thử nghiệm Bổ sung Độ phủ tập `dev` (Trước vs. Sau khi thêm 50 đơn WildReceipt từ `dev_100_hand_labelled.csv`)

Sau khi Phương Anh bổ sung **50 hóa đơn WildReceipt mới** vào tập `dev` (`dev_100_hand_labelled.csv` trên nhánh `origin/data`, đã kiểm tra **0/100 trùng exact ID và 0/100 trùng hash stem** với 200 đơn `test_200`), nhóm giữ nguyên `M4 Agent thuần` và **chỉ nâng cấp `categorizer.py` (v8)** + huấn luyện lại `M3` dựa trên đúng 50 đơn `dev` mới này (tách CamelCase, sửa `0` giữa chữ cái ngắn, bổ sung từ điển tiếng Anh & luật đối xứng `SUPERMARKET_STORE_RE` / `CARWASH_STORE_RE`).

### Bảng Đối chiếu Trước (Dev cũ 120 SROIE) vs. Sau (Dev mới 100 đa miền = 50 SROIE + 50 WildReceipt) trên cùng `test_200` (`701` món)

| Mô hình | Trước (`dev` 120 SROIE)<br>Acc / WildReceipt / Other / Macro-F1 (9 nhóm) | Sau (`dev` 100 đa miền + v8)<br>Acc / WildReceipt / Other / Macro-F1 (9 nhóm) | Mức cải thiện |
| :--- | :---: | :---: | :--- |
| **M1 – Rule thô** | `30.0%` / `9.8%` / `70.6%` / `0.361` | `34.2%` / `16.2%` / `60.9%` / `0.411` | `+4.2%` Acc (`+6.4%` WildReceipt) |
| **M2 – Rule (v7 → v8)** | `46.6%` / `23.3%` / `45.2%` / `0.492` | **`53.8%`** / **`33.7%`** / **`39.2%`** / **`0.583`** | **`+7.2%` Acc**, **`+10.4%` WildReceipt**, SROIE giữ nguyên **`97.7%`**; F1 nhóm `03` tăng **`0.40 → 0.76`**, nhóm `13` tăng **`0.21 → 0.44`** |
| **M3 – Classical ML** *(train `323 → 420` dev)* | `20.8%` / `7.9%` / `81.6%` / `0.227` | **`27.8%`** / **`23.7%`** / **`69.9%`** / `0.175` | **`+7.0%` Acc**, **`+15.8%` WildReceipt** *(không ngưỡng: `42.7% → 48.5%`; vẫn `0.00` F1 ở 5 nhóm hiếm `02, 03, 06, 07, 13`)* |
| **M4 – Agent thuần** *(giữ nguyên)* | **`88.4%`** / **`88.8%`** / `7.8%` / **`0.891`** | **`88.4%`** / **`88.8%`** / `7.8%` / **`0.891`** | Không sửa (giữ làm mốc chuẩn, tốn `100%` API) |
| **M5 – Hybrid (Rule + Gemini)** | `79.0%` / `71.7%` / `6.8%` / `0.802` *(gửi `45.2%` API)* | **`85.9%`** / **`81.7%`** / **`6.7%`** / **`0.880`** *(gửi **`54.2%`** API, `HYBRID_RULE_MIN_CONF = 0.80` chọn trên `dev_100`)* | **`+6.9%` Acc**, **`+10.0%` WildReceipt**, **thắng/hòa M4 ở `5/9` nhóm COICOP** (`02: 0.87`, `03: 0.86`, `05: 0.93`, `07: 0.78`, `13: 0.88`), SROIE **`95.0%`** (+7.3% > M4), **tiết kiệm `45.8%` lượt gọi API**! |

> **Cơ sở toán học chọn `HYBRID_RULE_MIN_CONF = 0.80` (100% trên `dev_100`, không nhìn `test_200`):**
> Trên `444` món của `dev_100` (`50 SROIE + 50 WildReceipt`), các ca Luật chấm `< 0.80` (khớp từ ghép `0.65`, fuzzy `0.70`, tiền tố `0.75`) chỉ đạt độ chính xác **`19/30 = 63.3%`** (riêng mức `0.70` chỉ **`8/17 = 47.1%`**), trong khi các ca `>= 0.80` đạt **`249/282 = 88.3%`** (chênh lệch **`+25.0%`**). Do đó hệ thống giữ `THRESHOLD = 0.60` cho chế độ Offline (M2), và đặt riêng `HYBRID_RULE_MIN_CONF = 0.80` cho chế độ Hybrid (M5): chỉ tin Luật ở các khớp mạnh `>= 0.80`, còn khớp yếu `< 0.80` và `Other` đều chuyển Gemini kiểm tra (nếu API lỗi vẫn rơi về kết quả luật).

*(Trên bản sạch 0% phơi nhiễm `617` món: M2 tăng `39.7% → 47.8%`, M3 tăng `18.6% → 26.6%`, M5 tăng `76.5% → 84.3%` với `Other = 7.6%` — chi tiết tại `results/categorizer/compare_test_200_after_dev100.md` và `compare_test_200_after_dev100_clean.md`).*

---

## 5. Các sản phẩm bàn giao sẵn trong Repo

* **Bộ nhớ tự học bền vững xuyên hóa đơn:** `src/categorizer/categorizer.py` (lưu `results/categorizer/learned_rules.json` + tự rút trích từ khóa OOV, đã tách riêng khỏi test/demo/benchmark).
* **Script so sánh 5 mô hình + Batch Gemini API:** `scripts/compare_models.py`, `src/categorizer/llm_fallback.py` (model `gemini-3.5-flash-lite`, gộp 25 món/batch, có cache JSON).
* **Kiểm toán độ phủ 200 hóa đơn:** `scripts/coverage_audit.py` → `results/coverage_audit.md`.
* **Số liệu đầy đủ (JSON/MD/CSV):** `results/categorizer/compare_test_200.md`, `compare_test_200_clean.md`, `compare_test_200_sweep.csv`.
* **3 Biểu đồ chèn thẳng vào Slide Final:**
  1. `results/categorizer/chart_5_models_comparison.png` *(So sánh 5 mô hình: Accuracy theo miền + Macro-F1 / Other / Chi phí API)*
  2. `results/categorizer/chart_per_class_f1_9_coicop.png` *(F1-Score trên đủ 9/9 nhóm COICOP)*
  3. `results/categorizer/compare_test_200_sweep.png` *(Đường cong quét ngưỡng M2 bậc thang vs M3 mượt)*
