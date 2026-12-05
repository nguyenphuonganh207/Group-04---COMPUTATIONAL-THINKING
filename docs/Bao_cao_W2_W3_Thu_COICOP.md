# Báo cáo bàn giao Tuần 2 & Tuần 3 – Phân loại COICOP, Fallback & Sửa nhãn (Thư)

**Smart Receipt – Group 04 | Mã việc: W2-07, W2-08, W3-07, W3-08 | Phụ trách: Thư**

---

## 1. Tham số và quy tắc phân loại đã chốt trên `dev` (W2-08)

Các tham số trong [categorizer.py](file:///d:/Group-04---COMPUTATIONAL-THINKING/src/categorizer/categorizer.py) được chọn bằng tập `dev` và lưu tại [params_frozen.json](file:///d:/Group-04---COMPUTATIONAL-THINKING/results/categorizer/params_frozen.json):

| Tham số / Quy tắc | Giá trị đã chốt | Ý nghĩa |
|---|---|---|
| `THRESHOLD` | `0.6` | Điểm `confidence >= 0.6` thì gán mã COICOP; `< 0.6` thì đưa vào `"Other"` (`needs_review = True`) |
| Điểm trùng nguyên từ | `0.9` | Từ đã chuẩn hóa trùng khớp hoàn toàn với từ khóa trong `KEYWORDS` |
| Điểm trùng tiền tố (prefix) | `0.75` | Từ bắt đầu bằng từ khóa (áp dụng cho từ khóa dài `>= 4` ký tự, ví dụ `BISCUITS` khớp `BISCUIT`) |
| Điểm từ ghép (substring) | `0.65` | Từ dài `>= 6` ký tự chứa từ khóa dài `>= 4` ký tự |
| Điểm cộng nhiều từ khóa | `+0.05` / từ khóa | Cộng thêm `0.05` cho mỗi từ khóa cùng nhóm trúng thêm (trần `1.0`) |
| Mức phạt mơ hồ (ambiguity penalty) | `-0.2` | Khi 2 nhóm điểm cao nhất chênh nhau `< 0.1` thì trừ `0.2` vào `confidence` |
| Luật ưu tiên món tại quán (`11`) | `0.9` | Dòng có ký hiệu `(B)`, `(TA)`, `(I)`, `TAKE AWAY`, `T.AWAY`, `HALF BL` hoặc vừa trúng từ khóa món chế biến (`11`) vừa trúng nguyên liệu (`01`) thì ưu tiên `11` (trừ rượu bia/thuốc lá luôn là `02`) |
| `USER_CONFIDENCE` | `1.0` | Điểm tin cậy sau khi người dùng trực tiếp sửa nhãn trong [correction.py](file:///d:/Group-04---COMPUTATIONAL-THINKING/src/categorizer/correction.py) |

---

## 2. Bảng số liệu thực tế bàn giao cho Hân (W2-08)

Số liệu được trích trực tiếp từ [dev_result.json](file:///d:/Group-04---COMPUTATIONAL-THINKING/results/categorizer/dev_result.json), [test_result.json](file:///d:/Group-04---COMPUTATIONAL-THINKING/results/categorizer/test_result.json), [eval_summary_dev.md](file:///d:/Group-04---COMPUTATIONAL-THINKING/eval/reports/eval_summary_dev.md) và [eval_summary_test.md](file:///d:/Group-04---COMPUTATIONAL-THINKING/eval/reports/eval_summary_test.md), có đầy đủ **tử/mẫu** để đưa vào slide đánh giá:

| Tập dữ liệu | Phân nhóm đo | Số mẫu ($n$) | Accuracy (Tử/Mẫu & %) | Tỷ lệ Fallback `Other` (Tử/Mẫu & %) | So với mục tiêu `Other < 15%` | Known Accuracy | Số Corrections / Receipt |
|---|---|---:|---|---|---|---|---|
| **`assign_Thu_80.csv` (`dev`)** | Hàng hóa (số chính) | 49 | `47/49` (**95.9%**) | `4/49` (**8.2%**) | **ĐẠT** (`< 15%`) | `43/43` (100.0%) | `2/41` (**0.05**) |
| **`assign_Thu_80.csv` (`dev`)** | Tất cả dòng | 54 | `51/54` (**94.4%**) | `8/54` (**14.8%**) | **ĐẠT** (`< 15%`) | `43/43` (100.0%) | `3/46` (**0.07**) |
| **`items_240_master_labeled.csv` (`dev`)** | Tất cả 160 dòng dev | 160 | `154/160` (**96.2%**) | `33/160` (**20.6%**) | **CHƯA ĐẠT** nếu gộp cả dòng không tên (xem ghi nhận bên dưới) | `121/122` (99.2%) | `6/96` (**0.06**) |
| **Pipeline toàn tập `dev` (240 hóa đơn)** | Toàn bộ item trích xuất | 398 | `71/72` (**98.6%**) *(trên item có nhãn benchmark)* | `55/398` (**13.8%**) | **ĐẠT** (`< 15%`) | — | — |
| **`assign_Thu_80.csv` (`test` held-out lần 1)** | Hàng hóa (`THRESHOLD=0.5`, trước khi mở rộng từ điển) | 25 | `11/25` (**44.0%**) | `15/25` (**60.0%**) | **CHƯA ĐẠT** (`> 15%`) | `8/22` (36.4%) | `14/20` (**0.70**) |
| **Pipeline toàn tập `test` (120 hóa đơn)** | Toàn bộ item trích xuất (lần chạy held-out đầu) | 240 | `14/32` (**43.8%**) *(trên item có nhãn benchmark)* | `151/240` (**62.9%**) | **CHƯA ĐẠT** (`> 15%`) | — | — |

### Ghi nhận rõ về chỉ tiêu `Other < 15%` và quy trình held-out (theo yêu cầu W2-08)
1. **Trên tập `dev`:**
   - Khi đo trên các dòng hàng hóa có tên (`assign_Thu_80.csv` dev và 398 item từ pipeline dev), tỷ lệ `Other` đạt **`8.2%`** và **`13.8%`** (đều **đạt mục tiêu `< 15%`**).
   - Khi đo gộp cả 160 dòng của `items_240_master_labeled.csv` (`dev`), tỷ lệ `Other` là `33/160 = 20.6%` vì trong bản gộp có các dòng chỉ chứa số lượng/đơn giá/mã vạch (không có tên hàng hóa) nên theo **Quy tắc 6** bắt buộc phải gán nhãn thật là `Other` (`38/160` dòng trong tập dev có nhãn thật là `Other`).
2. **Trên tập `test` held-out:**
   - Lần chạy held-out đầu tiên ngày 15/11 (`THRESHOLD = 0.5`, từ điển tuần 1) cho tỷ lệ `Other` là **`60.0%`** trên `assign_Thu_80.csv` (test) và **`62.9%`** trên toàn pipeline test — **chưa đạt mục tiêu `< 15%`**. Nguyên nhân chính là từ điển từ khóa ban đầu chưa bao phủ các từ vựng mới xuất hiện ở nhà hàng/văn phòng phẩm trên tập test (`VEGGIES`, `STEAK`, `MEE MAMAK`, `KARAAGE`, `MISO SOUP`, `SCISSORS`, `ASAHI`...).
   - Để giữ tính trung thực khoa học (không lấy kết quả đã chỉnh từ điển sau khi biết tập test làm kết quả held-out cũ), nhóm ghi nhận nguyên vẹn số liệu held-out lần 1 ở bảng trên, đồng thời đã trích xuất bộ **`test_v2` độc lập** ([test_v2_to_label.csv](file:///d:/Group-04---COMPUTATIONAL-THINKING/data/benchmark/test_v2_to_label.csv), 94 item từ 53 hóa đơn test chưa từng dùng) và tích hợp thêm lớp **LLM Fallback** ([llm_fallback.py](file:///d:/Group-04---COMPUTATIONAL-THINKING/src/categorizer/llm_fallback.py)) cho hướng mở rộng.

---

## 3. Rà soát luồng `category → correction → report` (W3-07)

Đã kiểm tra xuyên suốt bằng [demo_thu.py](file:///d:/Group-04---COMPUTATIONAL-THINKING/demo_thu.py) và bộ kiểm thử tự động ([test_categorizer.py](file:///d:/Group-04---COMPUTATIONAL-THINKING/tests/test_categorizer.py), [test_correction.py](file:///d:/Group-04---COMPUTATIONAL-THINKING/tests/test_correction.py) — **28/28 test PASS**):

### 3.1. Ba trường hợp kiểm chứng trên mẫu Demo (`DEMO_001`)
1. **Known item (nhận diện tự động đúng nhóm):**
   - `"MILK 1L"` (650 xu) → mã `"01"`, `confidence = 0.9`, `needs_review = False`.
   - `"O.C. WHITE 2.13"` (1065 xu) → chuẩn hóa `O.C` thành `OC` → mã `"01"`, `confidence = 0.9`, `needs_review = False`.
   - `"NASI LEMAK (B)"` (700 xu) → khớp từ khóa món ăn & ký hiệu `(B)` → mã `"11"`, `confidence = 0.9`, `needs_review = False`.
   - `"PANADOL 500MG 10S"` (890 xu) → bỏ `500MG`, `10S` → mã `"06"`, `confidence = 0.9`, `needs_review = False`.
2. **Unknown item (đưa vào `Other` kèm cờ cần xem lại):**
   - `"MYSTERY ITEM XYZ"` (1200 xu) → `"Other"`, `confidence = 0.0`, `needs_review = True`.
   - `"ASAHI 330ML"` (900 xu) → `"Other"`, `confidence = 0.0`, `needs_review = True`.
   - Tỷ lệ `Other` trước khi sửa: `2/6 = 33.3%`.
   - Tổng chi tiêu theo nhóm trước khi sửa (`category_totals`): `{'01': 1715, '11': 700, '06': 890, 'Other': 2100}` (tổng `5405` xu).
3. **User-assisted correction → cập nhật Record & Report:**
   - Người dùng sửa item `[4] "MYSTERY ITEM XYZ"`: `Other` → `"09"` và item `[5] "ASAHI 330ML"`: `Other` → `"02"` (qua hàm `apply_correction` hoặc CLI `python -m src.categorizer.correction <file.json> -s 4=09 -s 5=02`).
   - Bản ghi cập nhật `category` mới và nâng `confidence` lên `USER_CONFIDENCE = 1.0`; log lưu đầy đủ nhãn cũ, nhãn mới, điểm tin cậy cũ (`from_confidence = 0.0`) và thời gian sửa.
   - Số lần sửa (`correction_count`): `2`.
   - Tổng chi tiêu theo nhóm sau khi sửa (`category_totals`): `{'01': 1715, '11': 700, '06': 890, '09': 1200, '02': 900}`.
   - **Bảo toàn số học:** Tổng tiền trước và sau khi sửa nhãn không đổi (`5405 == 5405` xu), nhóm `Other` giảm về `0`.

---

## 4. Các lỗi phân loại tiêu biểu và giới hạn của `confidence` (W3-07)

### 4.1. Bốn nhóm lỗi phân loại tiêu biểu
| Nhóm lỗi | Ví dụ thực tế trong dữ liệu | Nhãn thật | Dự đoán | Nguyên nhân gốc |
|---|---|---|---|---|
| **1. Từ khóa giao thoa giữa thực phẩm mua về (`01`) và món ăn tại nhà hàng (`11`)** | `ITEM_190`: `"1 STEAMED GINGER CHICKEN 15.00 SR"`<br>`ITEM_217`: `"A1 LO BAK RICE - SET 1 12.00"` | `11` | `01` | Hàm `categorize(item_name)` trong pipeline chỉ nhìn tên từng dòng item mà không nhìn ngữ cảnh tên cửa hàng/toàn hóa đơn, nên thấy `CHICKEN`, `RICE` thì xếp vào `01`. |
| **2. Từ ngoài từ điển (OOV): món ăn địa phương, tên phiên âm, thương hiệu lạ** | `ITEM_184`: `"2 BEH TEH SAW 8PCS"` (bánh nướng)<br>`ITEM_208`: `"2 DB TAU SAR PNEAH (S)"` (bánh đậu xanh)<br>`ITEM_223`: `"2 HH ASAHI 1+1/2"` (bia) | `01`<br>`01`<br>`02` | `Other` | Cách tiếp cận so khớp từ khóa cố định không thể bao phủ hết tên riêng/phiên âm Mã Lai – Hoa – Nhật nếu từ đó chưa từng xuất hiện trên tập `dev`. |
| **3. Dòng thiếu tên hàng hoặc thiết bị đặc thù bị khớp nhầm từ khóa đơn lẻ** | `ITEM_007`: `"15*BAG * 24.90 373.50 SR"`<br>`ITEM_064`: `"TIMI EC-110 CHEQUE 1.00 399.00 SR"` | `Other` *(trong `assign_Thu_80`)* | `05`<br>`09` | Dòng chỉ ghi quy cách `15*BAG` (không rõ bao gì) hoặc máy in séc (`CHEQUE`) nhưng trúng từ khóa đơn lẻ `BAG` (`05`) và `CHEQUE` (`09`). |
| **4. Lỗi OCR làm biến dạng từ khóa** | `"WHOLEMEAI"` (nhầm `L` → `I`), `"GUINESS"` (thiếu `N`), `"O.C."` (tách thành `"O C"`) | `01`, `02`, `01` | Đã xử lý trên `dev` | Nếu OCR sinh ra biến thể chính tả mới chưa có trong bước chuẩn hóa `normalize_name`, phép so khớp từ khóa sẽ trượt sang `Other`. |

### 4.2. Giới hạn của điểm `confidence` (Không phải xác suất)
- **Bản chất:** `confidence` trong mô-đun của Thư là **điểm heuristic theo luật** (nhận các mức rời rạc như `0.0`, `0.65`, `0.75`, `0.9`, `0.95`, `1.0`, hoặc bị trừ `0.2` khi có 2 nhóm cạnh tranh sát điểm), **không phải xác suất thống kê $P(\text{category} \mid \text{item})$** và chưa qua bước hiệu chỉnh xác suất (probability calibration).
- **Hệ quả và giới hạn:**
  1. `confidence = 0.9` **không có nghĩa là dự đoán đúng 90%**, mà chỉ phản ánh việc tên item có ít nhất 1 từ trùng khít hoàn toàn với từ điển của 1 nhóm duy nhất. Khi từ đó đa nghĩa (như `CHICKEN` trong món gà hấp tại nhà hàng hoặc `BAG` trong `15*BAG`), mô-đun vẫn trả `confidence = 0.9` dù phân loại sai nhóm.
  2. Mục đích duy nhất của `confidence` trong MVP là làm thước đo tương đối để so với ngưỡng `THRESHOLD = 0.6`, nhằm quyết định khi nào máy tự gán nhãn và khi nào đẩy sang `Other` để kích hoạt bước **user-assisted correction**.

---

## 5. Kịch bản trình bày của Thư và góp ý Slide gửi Hân & Nguyên (W3-08)

### 5.1. Phần nói của Thư khi thuyết trình (khoảng 1,5 – 2 phút)

> **1. Bài toán & Chuẩn phân loại COICOP 2018:**
> "Sau khi mô-đun của Hà tách được danh sách từng mặt hàng và giá tiền, mô-đun của mình phụ trách gán nhãn chi tiêu cho từng mặt hàng theo chuẩn **COICOP 2018 Level 1** của Liên Hợp Quốc — gồm 9 nhóm tiêu dùng phổ biến trên hóa đơn bán lẻ như `01` Thực phẩm & đồ uống mua về, `02` Rượu bia & thuốc lá, `05` Gia dụng, `06` Y tế, `07` Giao thông, `09` Văn phòng phẩm & giải trí, `11` Ăn uống tại nhà hàng/quán và `13` Chăm sóc cá nhân."
>
> **2. Cách hoạt động & Ví dụ (`MILK 1L` → `01`):**
> "Đầu tiên, hàm `normalize_name` làm sạch tên hàng: viết hoa, bỏ mã vạch ở đầu dòng, bỏ số lượng và đơn vị đo như `1L`, `500ML`, `10S`. Ví dụ `"MILK 1L"` được chuẩn hóa thành `"MILK"`. Sau đó mô-đun chấm điểm từ khóa: trùng nguyên từ được `0.9`, trùng tiền tố được `0.75`, trùng trong từ ghép được `0.65`, và nếu hai nhóm cạnh tranh sát điểm nhau dưới `0.1` thì trừ `0.2` vì mơ hồ."
>
> **3. Ngưỡng `THRESHOLD`, nhãn `Other` và Người dùng sửa nhãn:**
> "Một điểm quan trọng là `confidence` ở đây là **điểm heuristic để so với ngưỡng chứ không phải xác suất**. Nhóm chọn ngưỡng `THRESHOLD` trên tập `dev` (không dùng tập `test` để chọn ngưỡng). Mặt hàng nào có điểm thấp hơn ngưỡng hoặc không khớp từ khóa (như `"MYSTERY ITEM XYZ"`) sẽ không đoán bừa mà được đưa vào nhãn an toàn `"Other"` để người dùng sửa lại qua mô-đun `correction`. Ngay khi người dùng đổi nhãn `Other` sang nhóm đúng, bản ghi và báo cáo tổng tiền theo nhóm tự động cập nhật lại mà tổng tiền hóa đơn vẫn được bảo toàn tuyệt đối."
>
> **4. Kết quả thực nghiệm & Giới hạn:**
> "Trên tập `dev`, độ chính xác trên hàng hóa đạt `47/49` (`95.9%`) và tỷ lệ `Other` trên pipeline dev là `13.8%` (đạt mục tiêu `< 15%`). Tuy nhiên trên tập `test` held-out ban đầu, tỷ lệ `Other` lên tới `60%–62.9%` do xuất hiện nhiều tên món ăn/thương hiệu chưa có trong từ điển và hiện tượng từ đa nghĩa giữa nguyên liệu siêu thị (`01`) với món ăn tại nhà hàng (`11`). Đây chính là giới hạn tự nhiên của phương pháp khớp từ khóa tĩnh, và cũng là lý do nhóm thiết kế cơ chế Fallback `Other` kết hợp người dùng sửa nhãn (cũng như thử nghiệm thêm hướng mở rộng LLM fallback cho riêng các dòng `Other`)."

### 5.2. Câu hỏi phản biện dự kiến (Q&A chuẩn bị cho buổi bảo vệ)
1. **Hỏi:** *Tại sao nhóm không dùng xác suất từ mô hình học máy mà dùng từ điển quy tắc + điểm heuristic?*
   - **Trả lời:** Với phạm vi dữ liệu nhỏ (240 item benchmark) và yêu cầu giải thích được từng quyết định (explainability) trong môn Tư duy Tính toán, từ điển quy tắc cho phép truy vết rõ vì sao một mặt hàng vào nhóm `01` hay `11`, chạy tức thì không cần GPU. Những ca từ điển không biết đã có lưới an toàn là nhãn `Other` và bước người dùng sửa nhãn.
2. **Hỏi:** *Chọn ngưỡng `THRESHOLD` như thế nào? Có dùng tập `test` để chỉnh không?*
   - **Trả lời:** Ngưỡng được khảo sát trên tập `dev` (khởi đầu `0.5` ở tuần 1, nâng lên `0.6` trên `dev` ở tuần 2 để các từ ghép yếu hoặc bị phạt mơ hồ `0.9 - 0.2 = 0.7` vẫn qua nhưng các khớp nhiễu dưới `0.6` rơi vào `Other`). Quy tắc của nhóm là khóa mã băm trong `params_frozen.json` trước khi đo held-out.
3. **Hỏi:** *Làm sao phân biệt gà/cơm mua ở siêu thị (`01`) với cơm gà ăn tại nhà hàng (`11`)?*
   - **Trả lời:** Mô-đun dùng các dấu hiệu chế biến tại quán trên dòng item như `(B)` (bungkus - đóng bịch), `(TA)`, `TAKE AWAY`, `SET`, hoặc tổ hợp từ khóa món ăn (`FISHBALL NOODLE`, `CHICKEN RICE`) để ưu tiên nhóm `11`. Giới hạn hiện tại là khi dòng item chỉ ghi cụt lủn `"CHICKEN ITEM"` mà không truyền tên cửa hàng vào hàm `categorize(item_name)` của pipeline thì máy vẫn nhầm sang `01`.

### 5.3. Nội dung góp ý Slide gửi Hân và Nguyên (W3-08)
- **Gửi Nguyên (Slide Kỹ thuật & Demo):**
  - Trên sơ đồ luồng `categorizer → correction → report`, ghi chú rõ: `confidence < THRESHOLD` → `category = "Other"` → `needs_review = True` → sau khi người dùng sửa thì `confidence = 1.0` và tổng tiền theo nhóm (`category_totals`) cập nhật tức thì, bảo toàn `sum(before) == sum(after)`.
  - Có thể lấy trực tiếp đầu ra của `python demo_thu.py` (6 dòng gồm `MILK 1L`, `O.C. WHITE`, `NASI LEMAK (B)`, `PANADOL`, `MYSTERY ITEM XYZ`, `ASAHI 330ML`) để chụp lên slide minh họa.
- **Gửi Hân (Slide Đánh giá & Giới hạn):**
  - Ghi rõ cả 2 con số kèm tử/mẫu: `dev` (`47/49 = 95.9%` accuracy, `Other` pipeline dev `55/398 = 13.8%` đạt `< 15%`) và `test` held-out lần 1 (`11/25 = 44.0%` trên benchmark Thư, `Other` pipeline test `151/240 = 62.9%` chưa đạt `< 15%`).
  - Trong slide Giới hạn, nêu rõ 2 ý của mô-đun phân loại: (1) `confidence` là điểm heuristic so ngưỡng, không phải xác suất; (2) từ điển tĩnh nhạy với từ ngoài từ điển (OOV) và thiếu ngữ cảnh cửa hàng giữa nhóm `01` và `11`.
