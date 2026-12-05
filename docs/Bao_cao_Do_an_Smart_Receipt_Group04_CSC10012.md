# ĐỒ ÁN: SMART RECEIPT – HỆ THỐNG PHÂN TÍCH VÀ PHÂN LOẠI HÓA ĐƠN THÔNG MINH

**MÔN HỌC:** TƯ DUY TÍNH TOÁN (COMPUTATIONAL THINKING)  
**Mã Học Phần:** CSC10012  
**Giảng Viên:** TS. Lê Trung Hoàng · ThS. Mai Anh Tuấn · ThS. Nguyễn Trọng Thuận  
**Lớp:** 25C04  
**Nhóm:** Nhóm 04 – Ngũ Long Công Chúa  
**Thành Viên:**
- 20127212 – Dương Minh Anh Khôi
- 25127180 – Nguyễn Phương Anh
- 25127240 – Hiếu Anh Thư
- 25127318 – Huỳnh Thị Thanh Hà
- 25127324 – Nguyễn Ngọc Gia Hân
- 25127433 – Lê Hà Nguyên

*Thành phố Hồ Chí Minh, tháng 12 năm 2026*

---

## Chương 1: Tổng quan bài toán và kiến trúc hệ thống

### 1.1. Mục tiêu và bối cảnh bài toán

Trong quản lý chi tiêu cá nhân và kế toán bán lẻ, việc nhập liệu thủ công từ hóa đơn giấy tốn nhiều thời gian và dễ sai sót. Tuy nhiên, dữ liệu văn bản thô sinh ra từ các công cụ nhận dạng ký tự quang học (OCR) trong thực tế lại rất hỗn loạn: chữ bị mờ hoặc sai chính tả, tên sản phẩm bị viết tắt hoặc dính liền không dấu cách, giá tiền bị tách xuống dòng khác, bố cục hóa đơn thay đổi hoàn toàn giữa các quốc gia và cửa hàng, thậm chí người dùng có thể tải nhầm các tài liệu không phải hóa đơn như thực đơn nhà hàng hay bảng báo giá.

Đồ án **Smart Receipt** xây dựng một hệ thống khép kín (end-to-end) chuyển đổi dữ liệu OCR hóa đơn thô thành bản ghi chi tiêu có cấu trúc, đảm bảo kiểm chứng chính xác về mặt số học đến từng đơn vị tiền tệ nhỏ nhất, phân loại mặt hàng theo chuẩn quốc tế **COICOP 2018 Level 1**, ngăn chặn rác đầu vào, cho phép người dùng xem xét và chỉnh sửa trước khi lưu, đồng thời ghi nhớ bền vững hành vi gán nhãn của người dùng để tự động nhận diện ở các hóa đơn mới trong tương lai.

### 1.2. Kiến trúc Pipeline 7 bước và lý do lựa chọn mô hình Hybrid

Thay vì xây dựng một khối xử lý đơn nhất khó bảo trì hoặc đẩy toàn bộ dữ liệu sang mô hình ngôn ngữ lớn (LLM) gây tốn kém chi phí và phát sinh ảo giác số học, nhóm áp dụng tư duy phân rã bài toán (Decomposition) để thiết kế kiến trúc **Pipeline 7 bước mô-đun hóa** kết hợp chiến lược **Hybrid (Luật xác định + LLM có kiểm soát + Bộ nhớ tự học)**:

- **Bước 1 & 2 – Nạp và chuẩn hóa dữ liệu (`Loader & Normalizer`):** Đọc tệp OCR có tọa độ bounding box, bỏ qua an toàn các dòng hỏng kèm cảnh báo, chuẩn hóa ký tự và chuyển đổi toàn bộ giá trị tiền tệ sang số nguyên theo đơn vị nhỏ nhất (`int cents`) để loại bỏ tuyệt đối sai số dấu phẩy động.
- **Bước 3 – Phân tách vùng ngữ nghĩa (`Semantic Splitter`):** Gom các hộp OCR theo tọa độ trục tung thành từng dòng văn bản và phân vùng tự động thành ba khu vực `HEADER`, `BODY` và `FOOTER`.
- **Bước 4 – Bộ lọc đầu vào (`Guardrail`):** Chấm điểm bằng chứng cấu trúc hóa đơn trong chưa đầy 1 mili-giây để chặn các tài liệu không phải hóa đơn bán lẻ ngay trước khi chạy các tầng tốn tài nguyên.
- **Bước 5 – Trích xuất đầu/cuối và tách mặt hàng (`Header/Footer Extractor`, `Hybrid Item Parser`, `Arithmetic Checker`):** Trích xuất tên cửa hàng, ngày mua, thuế, giảm giá và tổng tiền; tách chi tiết từng dòng hàng bằng bộ luật trước, chỉ kích hoạt LLM hỗ trợ khi phát hiện lệch số học kèm lớp kiểm duyệt `Arbiter` tuyệt đối không cho phép AI bịa số tiền không có trên hóa đơn.
- **Bước 6 – Phân loại chi tiêu và bộ nhớ tự học (`Hybrid COICOP Categorizer` & `learned_rules.json`):** Phân loại từng mặt hàng vào 9 nhóm COICOP 2018 hoặc rơi an toàn về `Other`; ưu tiên bộ nhớ người dùng đã học và luật tin cậy cao chạy cục bộ, chỉ chuyển các mặt hàng `Other` hoặc khớp yếu sang Gemini LLM.
- **Bước 7 – Ứng dụng Web và quy trình Human-in-the-loop:** Giao diện web trực quan (FastAPI + React Cartoon UI + hướng tích hợp Supabase/Docker) hỗ trợ tải hóa đơn, xem xét và chỉnh sửa thông tin (`store`, `date`, `total`, danh sách món), gán nhãn riêng cho các món `Other` để lưu vào `learned_rules.json`, và trực quan hóa báo cáo chi tiêu.

### 1.3. Tổ chức mã nguồn hệ thống

Toàn bộ dự án được phát triển bằng Python 3.11+ (phần lõi hoàn toàn dùng thư viện chuẩn, kể cả lời gọi Gemini REST API qua `urllib`), FastAPI cho tầng API và React/Vite cho giao diện người dùng, tổ chức thành các mô-đun độc lập theo đúng phân công từng thành viên:

- **src/loader/ và src/normalizer/:** Nạp tệp OCR 8 tọa độ, xử lý ngoại lệ định dạng và chuẩn hóa văn bản/số liệu (Phương Anh).
- **src/schema/ và src/pipeline/:** Định nghĩa hợp đồng dữ liệu JSON, hàm kiểm định `validate_record()`, khung điều phối 7 bước `Pipeline` cùng chế độ chạy nghiêm ngặt `--strict` (Phương Anh).
- **src/semantic_splitter/ và src/header_footer/:** Gom cụm tọa độ dòng, phân vùng `HEADER/BODY/FOOTER` và trích xuất tên cửa hàng, ngày tháng, các ứng viên tổng tiền (Anh Khôi).
- **src/guardrail/:** Bộ lọc bằng chứng 8 điểm phân biệt hóa đơn bán lẻ với tài liệu phi hóa đơn (Nguyên).
- **src/item_parser/ và src/arithmetic.py:** Tách dòng mặt hàng, lọc dòng khuyến mãi/nhiễu, bộ giải cứu `llm_parser.py` có lớp `Arbiter` và kiểm tra đối chiếu số học `check_totals()` (Hà).
- **src/categorizer/:** Bộ phân loại COICOP v8 đa miền (`categorizer.py`), bộ nhớ tự học bền vững `learned_rules.json`, gọi Gemini theo lô kèm bộ nhớ đệm (`llm_fallback.py`) và mô-đun ghi log sửa nhãn (`correction.py`) (Thư).
- **backend/ và frontend/:** Máy chủ API FastAPI (`routers/receipts.py`, `auth.py`, `dashboard.py`), giao diện React Cartoon UI (`DashboardPage`, `ReportsPage`, `AllReceiptsPage`, `AddReceiptPage`, `ReceiptReviewEditor`, `BudgetsPage`, `LoginPage`) và cấu hình triển khai Docker/Supabase (Hân, Nguyên, Anh Khôi, Thư).
- **scripts/ và tests/:** Các script kiểm toán độ phủ (`coverage_audit.py`), đánh giá Guardrail (`evaluate_guardrail_w02_milestone1.py`), so sánh 5 mô hình (`compare_models.py`), sinh biểu đồ (`generate_final_charts.py`) và bộ kiểm thử tự động `pytest` (461 test cases).

---

## Chương 2: Chuẩn hóa dữ liệu, hợp đồng Schema và kiểm toán độ phủ đa miền

### 2.1. Định dạng dữ liệu OCR đầu vào và chuẩn tiền tệ số nguyên cent

Hệ thống tiếp nhận tệp `.txt` trích xuất từ ảnh hóa đơn theo định dạng 8 tọa độ bốn góc chuẩn của tập SROIE và WildReceipt: mỗi dòng gồm `x1,y1,x2,y2,x3,y3,x4,y4,<văn bản>`, trong đó phần văn bản có thể chứa dấu phẩy. Tầng `Loader` sử dụng `split(",", 8)` để tách đúng 8 tọa độ đầu, gom thành khung bao `[x_min, y_min, x_max, y_max]` và bỏ qua an toàn các dòng thiếu tọa độ hoặc chuỗi rỗng kèm cảnh báo trong `validation.warnings` mà không làm sập chương trình. Ngoài ra, API web còn tự động chuyển đổi văn bản `.txt` thường sang tọa độ giả lập để vẫn đi qua đủ 7 bước xử lý.

Một nguyên tắc kỹ thuật xuyên suốt toàn hệ thống là lưu trữ toàn bộ giá trị tiền tệ (`unit_price`, `line_total`, `subtotal`, `tax`, `discount`, `rounding`, `extracted_total`, `calculated_total`) dưới dạng **số nguyên theo đơn vị nhỏ nhất (`int cents`)** — ví dụ số tiền `26.10` được lưu thành `2610`. Cách biểu diễn này loại bỏ triệt để sai số biểu diễn nhị phân IEEE-754 của kiểu số thực (`float`) khi cộng dồn hàng chục dòng hàng hóa và kiểm tra bảo toàn tổng chi tiêu trước/sau khi người dùng sửa nhãn.

### 2.2. Đặc tả Schema JSON và quản lý trạng thái kiểm duyệt

Để 6 thành viên phát triển song song 7 mô-đun độc lập mà vẫn tích hợp trơn tru, nhóm chốt hợp đồng dữ liệu JSON nghiêm ngặt trong `src/schema/schema.py` với hàm `validate_record()` từ chối mọi khóa lạ hoặc sai kiểu dữ liệu. Mỗi bản ghi đầu ra gồm các trường cố định: `receipt_id`, `guardrail` (`is_receipt`, `score`, `reasons`), `store`, `date`, `date_ambiguous`, danh sách `items` (mỗi phần tử chứa `name`, `quantity`, `unit_price`, `line_total`, `category`, `confidence`), đối tượng `totals` và trạng thái `validation`:

- **Trạng thái `OK`:** Hóa đơn vượt qua Guardrail, tổng các mặt hàng sau khi cộng thuế/trừ giảm giá khớp với tổng in trên hóa đơn trong phạm vi dung sai cho phép.
- **Trạng thái `NEEDS_REVIEW`:** Hóa đơn thật nhưng phát hiện lệch số học, thiếu ngày tháng/tổng tiền, ngày mơ hồ (`DD/MM` so với `MM/DD`) hoặc không trích được ứng viên tổng; giao diện sẽ tô vàng cảnh báo để người dùng kiểm tra và chỉnh sửa trước khi lưu.
- **Trạng thái `REJECTED`:** Không vượt qua Guardrail; hệ thống bỏ qua các bước trích xuất phía sau, giữ `items = []`, ghi rõ danh sách lý do trong `guardrail.reasons` và khóa chức năng lưu vào Workspace.

### 2.3. Mở rộng độ phủ tập dữ liệu đa miền và kiểm toán rò rỉ

Ở giai đoạn giữa kỳ, đánh giá chỉ thực hiện trên 80 dòng lấy mẫu ngẫu nhiên từ tập SROIE (Malaysia), dẫn đến mất cân bằng nghiêm trọng: độ phủ nhãn chỉ đạt `5/9` nhóm COICOP (`55.6%`), hoàn toàn không có mẫu nào (`0` mẫu) ở 4 nhóm `03` (Quần áo), `06` (Y tế), `07` (Giao thông) và `13` (Chăm sóc cá nhân). Để khắc phục triệt để phản biện về độ phủ và đánh giá khả năng tổng quát hóa thực tế, nhóm xây dựng bộ dữ liệu kiểm thử đa miền mới gán nhãn thủ công gồm **200 hóa đơn (`hand_labelled_test_200.csv`, 701 mặt hàng có nhãn)** kết hợp **80 hóa đơn SROIE (Malaysia – ảnh scan rõ nét, 220 món = 31%)** và **120 hóa đơn WildReceipt (Mỹ/Anh – ảnh chụp thực tế bị nghiêng và nhiễu OCR, 481 món = 69%)**. Song song đó, nhóm xây dựng tập phát triển đa miền mới **`dev_100` (`dev_100_hand_labelled.csv`, 100 hóa đơn = 50 SROIE + 50 WildReceipt, 444 món có nhãn / 420 món ngoài `Other`)** được kiểm tra tự động đảm bảo **0/100 trùng mã ID và 0/100 trùng mã băm tệp ảnh** với tập `test_200`.

| Mã COICOP | Mô tả nhóm chi tiêu (COICOP 2018 Level 1) | Test cũ (80 dòng) | Tập `dev_100` (100 đơn) | Tập `test_200` (200 đơn) | Đạt chuẩn R1 (>= 10) |
| :---: | :--- | :---: | :---: | :---: | :---: |
| `01` | Thực phẩm và đồ uống không cồn | 27 | 127 | **162** | Đạt |
| `02` | Đồ uống có cồn và thuốc lá | 2 | 2 | **48** | Đạt |
| `03` | Quần áo và giày dép | **0** | 6 | **35** | Đạt |
| `05` | Đồ gia dụng, ngũ kim và bảo trì nhà cửa | 5 | 87 | **71** | Đạt |
| `06` | Y tế và chăm sóc sức khỏe | **0** | 6 | **14** | Đạt |
| `07` | Giao thông, nhiên liệu và đỗ xe | **0** | 4 | **11** | Đạt |
| `09` | Giải trí, văn phòng phẩm và văn hóa | 3 | 16 | **34** | Đạt |
| `11` | Nhà hàng, quán ăn và dịch vụ lưu trú | 26 | 150 | **267** | Đạt |
| `13` | Chăm sóc cá nhân và hàng hóa khác | **0** | 20 | **22** | Đạt |
| `Other` | Ngoài danh mục / không rõ mặt hàng | 17 | 24 | **36** | — |
| **Tổng** | *(kèm 1 món mã `08` trong test và 2 món `08` trong dev)* | **80** | **444** | **701** | **9/9 (100%)** |

Kết quả kiểm toán tự động bằng `scripts/coverage_audit.py` xác nhận bộ `test_200` đạt chuẩn ở cả 4 tiêu chí cấu trúc: **R1 PASS** (phủ đủ `9/9` nhóm COICOP đều >= 11 món), **R4 PASS** (`163/200` khóa cửa hàng khác nhau, chuỗi nhiều nhất là `UNIHAKKA` chỉ chiếm `4.0% <= 5%`), **R5 PASS** (đa miền 2 nguồn Malaysia/Mỹ), và **R6 PASS** (đầy đủ bố cục thực tế gồm `141` món tách nhiều dòng, `65` dòng thuế, `17` dòng làm tròn, `16` dòng giảm giá, `4` món không in giá và `3` dòng phí phục vụ). Về tiêu chí chống rò rỉ **R3**, kiểm toán phát hiện `0/80` đơn SROIE trùng tập `dev`, nhưng có `22/80` đơn SROIE (`84/701` món = `12%`) từng xuất hiện ở bộ kiểm thử giữa kỳ `test v1`. Để đảm bảo tính trung thực khoa học tuyệt đối, nhóm công bố song song mọi chỉ số trên **toàn tập 701 món** và **tập con sạch 0% phơi nhiễm gồm 617 món** (loại bỏ hoàn toàn 22 hóa đơn đó).

---

## Chương 3: Thiết kế các mô-đun cốt lõi (Guardrail, Splitter, Extractor và Item Parser)

### 3.1. Bộ lọc đầu vào Guardrail và đánh giá trên 35 mẫu âm tính phân tầng

Mô-đun `src/guardrail/checker.py` sử dụng bốn nhóm bằng chứng hình học và ngữ nghĩa với tổng thang điểm tối đa là 8: dòng chứa từ khóa tổng tiền `TOTAL / GRAND TOTAL / NETT TOTAL` (loại trừ `SUBTOTAL`) đi kèm số tiền trong cửa sổ 3 dòng (`W_TOTAL = 3`), dòng ngày giao dịch (`W_DATE = 1`), số dòng kết thúc bằng giá tiền thẳng lề phải trong dung sai `right_margin_tol = 25` pixel (`+1`/dòng, tối đa `W_ALIGN_MAX = 3`), và từ khóa thuế `GST/VAT/SST` (`W_TAX = 1`). Tài liệu chỉ được chấp nhận khi đạt điểm `>= 5/8`, có ít nhất 1 dòng mặt hàng hợp lệ (kể cả dạng mã hàng hoặc tách 2 dòng), thỏa mãn điều kiện bắt buộc có dòng tổng (`REQUIRE_TOTAL = True`), và không chứa dấu hiệu sao kê tài khoản (`STATEMENT OF ACCOUNT`, `BALANCE B/F`).

Ở giữa kỳ, việc báo cáo Guardrail chặn `8/8 = 100%` trên 8 mẫu âm tính cũ tiềm ẩn rủi ro overfitting vì cỡ mẫu quá nhỏ (khoảng tin cậy 95% trải rộng từ `63.1%` đến `100%`). Do đó, nhóm giữ 8 mẫu cũ làm tập `Dev Negatives` và xây dựng độc lập **27 mẫu Held-out Negatives mới (`neg_09..neg_35`, nâng tổng số lên 35 mẫu)** chia theo 3 tầng độ khó: **Tier 1** (10 văn bản phi tài chính), **Tier 2** (10 chứng từ tài chính nhưng không phải hóa đơn bán lẻ) và **Tier 3** (7 mẫu đối kháng khó – *Hard Adversarial Negatives* như Báo giá B2B, Pro-forma Invoice, Đơn đặt hàng Purchase Order, Thực đơn cập nhật có ngày in và thuế SST, Phiếu giao hàng có giá, Hóa đơn viễn thông và Bảng ước tính sửa xe). Bảng dưới đây trình bày kết quả đánh đổi theo 5 mức ngưỡng trên bộ `200` hóa đơn Test và `35` mẫu âm tính (theo báo cáo Milestone 1 trong `reports/guardrail_milestone1_report.md`):

| Ngưỡng điểm | Recall tổng (200 đơn) | Phân rã theo miền (SROIE / WildReceipt) | Specificity chặn mẫu giả (35 mẫu) | Số mẫu giả lọt lưới | Nhận xét đánh đổi |
| :---: | :---: | :---: | :---: | :---: | :--- |
| `3 / 8` | 85.5% (171/200) | SROIE 80/80 · Wild 91/120 | 40.00% (14/35) | 21 mẫu | Quá lỏng, lọt 60% tài liệu giả |
| `4 / 8` | 73.0% (146/200) | SROIE 80/80 · Wild 66/120 | 54.29% (19/35) | 16 mẫu | Vẫn lọt nhiều thực đơn và báo giá |
| **`5 / 8` (Chốt)** | **59.5% (119/200)** | **SROIE 80/80 (100%) · Wild 39/120 (32.5%)** | **62.86% (22/35)** | **13 mẫu (6 Hard B2B)** | **Cân bằng tốt trong miền SROIE, bộc lộ rõ giới hạn Domain Shift** |
| `6 / 8` | 54.0% (108/200) | SROIE 72/80 · Wild 36/120 | 68.57% (24/35) | 11 mẫu | Bắt đầu từ chối nhầm 8 hóa đơn SROIE thật |
| `7 / 8` | 50.5% (101/200) | SROIE 71/80 · Wild 30/120 | 74.29% (26/35) | 9 mẫu | Quá khắt khe, mất gần nửa hóa đơn thật |

Kết quả thực nghiệm trung thực này chỉ ra hai giới hạn rõ ràng cần định hướng xử lý: thứ nhất, trên hóa đơn Mỹ (WildReceipt), việc dùng nhãn `TAX` thay cho `GST/VAT/SST`, lỗi OCR chèn khoảng trắng vào số tiền (`8 . 39`) và ảnh chụp mờ/nghiêng làm giảm Recall xuống `32.5%`; thứ hai, 6/7 mẫu đối kháng B2B (`neg_29..31, neg_33..35`) có cấu trúc hình học y hệt hóa đơn bán lẻ (đủ ngày, cột giá căn phải, thuế và tổng tiền) nên vượt qua bộ lọc cấu trúc và cần bổ sung tầng lọc từ khóa ngữ nghĩa chứng từ ở phiên bản tiếp theo.

### 3.2. Phân tách vùng ngữ nghĩa (Semantic Splitter) và trích xuất Header/Footer

Mô-đun `src/semantic_splitter/` giải quyết bài toán tái dựng thứ tự đọc từ các hộp OCR phân mảnh bằng thuật toán gom cụm theo tọa độ trục tung (`line_clustering.py`) dựa trên trung vị chiều cao chữ để nhóm chính xác các hộp cùng dòng ngay cả khi giấy hóa đơn bị chụp nghiêng nhẹ. Tiếp đó, bộ định tuyến ngữ nghĩa (`semantic_routing.py`) kết hợp các điểm neo (`body_anchor.py`) xác định ranh giới ba vùng: `HEADER` (tên cửa hàng, địa chỉ, số hóa đơn, ngày giờ), `BODY` (danh sách mặt hàng, số lượng, đơn giá, thành tiền) và `FOOTER` (tạm tính, thuế, giảm giá, làm tròn, tổng cộng và phương thức thanh toán).

Trên cơ sở các vùng đã tách, mô-đun `src/header_footer/extractor.py` trích xuất thông tin cửa hàng (`store`, hỗ trợ ghép tên thương hiệu kéo dài hai dòng kèm hậu tố `SDN BHD / ENTERPRISE`), chuẩn hóa ngày giao dịch (`date`) và gắn cờ `date_ambiguous` khi cả ngày và tháng đều nhỏ hơn hoặc bằng 12, đồng thời thu thập danh sách toàn bộ ứng viên tổng tiền (`total_candidates`) cùng thuế (`tax`), giảm giá (`discount`) và làm tròn (`rounding`) để chuyển sang bước đối chiếu số học.

### 3.3. Bộ tách mặt hàng Hybrid (Item Parser) và kiểm tra số học

Ở Stage 5, `src/item_parser/parser.py` phân tích từng dòng vùng `BODY` để tách cặp tên món, số lượng, đơn giá và thành tiền, hỗ trợ xử lý các ca thực tế phức tạp như: mặt hàng tách thành 2 dòng (tên ở dòng trên, số lượng và giá ở dòng dưới), dấu trừ đặt phía sau số tiền giảm giá (`11.60-`), khoảng trắng lỗi OCR quanh dấu chấm thập phân, và bộ lọc dòng nhiễu (`F-03 M1`) loại bỏ các dòng khuyến mãi, thông tin thanh toán hoặc dòng `0.00` trước khi đi xuống tầng phân loại COICOP.

Bước kiểm tra số học (`src/arithmetic.py` ủy quyền xuống `src/item_parser/checker.py`) kiểm chứng hai công thức phổ biến trên hóa đơn bán lẻ: giá chưa gồm thuế (`subtotal + tax - discount`) và giá đã bao gồm thuế GST (`subtotal - discount`), với dung sai khóa chặt ở `BASE_TOLERANCE = 0` và `MAX_ROUNDING_TOLERANCE = 10` xu (`tolerance = max(min(abs(rounding), 10), 0)`). Khi kết quả từ bộ luật bị lệch tổng hoặc rỗng, kiến trúc **Hybrid LLM Item Parser (`llm_parser.py`)** tự động kích hoạt Gemini để phân tích lại vùng `BODY` nhưng đi qua lớp kiểm duyệt **Arbiter**: chỉ chấp nhận kết quả khi mọi con số tiền tệ LLM trả về đều thật sự xuất hiện nguyên bản trên văn bản hóa đơn. Bảng sau tổng hợp kết quả đánh giá giữa Rule-only và Hybrid trên 200 hóa đơn Test:

| Chỉ số đánh giá (trên 200 đơn Test) | Rule-only Parser | Hybrid Parser (Trigger + Arbiter) | Mức thay đổi | Ghi chú kỹ thuật |
| :--- | :---: | :---: | :---: | :--- |
| Arithmetic OK (Tổng 200 đơn) | 68/200 (34.0%) | **72/200 (36.0%)** | `+4` đơn (`+2.0 pp`) | Cứu 4 hóa đơn SROIE từ `NEEDS_REVIEW` sang `OK` |
| Riêng tập SROIE (80 đơn scan rõ) | 62/80 (77.5%) | **66/80 (82.5%)** | **`+4` đơn (`+5.0 pp`)** | Hóa đơn rõ nét, ít nhiễu ký tự tiền tệ |
| Riêng tập WildReceipt (120 đơn chụp) | 6/120 (5.0%) | 6/120 (5.0%) | `0` | OCR đọc nhầm `$` thành số; hệ thống chủ động gắn cờ Review |
| **Items Strict F1 (Tên + SL + Tiền)** | 14.7% | **28.4%** | **`+13.7 pp` (~2x)** | Tăng gần gấp đôi nhờ sửa đúng tên món và số lượng |
| Items Amount-only F1 (Chỉ tính tiền) | 60.8% | 60.8% | `0.0 pp` | **Arbiter chặn an toàn 15 ca LLM bịa số** + 1 ca lệch tổng |
| Tỷ lệ đơn không cần gọi LLM | 100% | **45.5% (91/200)** | Tiết kiệm gần nửa | Chỉ gọi LLM khi bộ luật nghi ngờ lệch số học |

---

## Chương 4: Phân loại COICOP 2018, so sánh 5 mô hình và bộ nhớ tự học bền vững

### 4.1. Thiết kế Categorizer v8 đa miền và cơ sở chọn cổng tin cậy 0.80 trên dev_100

Mô-đun `src/categorizer/categorizer.py` gán nhãn từng mặt hàng vào 9 nhóm COICOP 2018 Level 1 (`01, 02, 03, 05, 06, 07, 09, 11, 13`) hoặc trả về nhãn an toàn `Other` khi độ tin cậy thấp. Dựa hoàn toàn trên tập phát triển đa miền **`dev_100`** (`50 SROIE + 50 WildReceipt`, `444` món, không nhìn vào `test_200`), nhóm nâng cấp bộ phân loại lên phiên bản **v8** với bốn cải tiến chính: (1) tách tự động các từ ghép CamelCase và sửa lỗi OCR số `0` nằm giữa các chữ cái ngắn (`T0P -> TOP`) mà không phá vỡ cơ chế khớp mờ từ dài (`PARACETAM0L`); (2) mở rộng từ vựng bán lẻ tiếng Anh Mỹ/Anh cho đủ 9 nhóm; (3) bổ sung luật ngữ cảnh cửa hàng đối xứng (`RESTAURANT_STORE_RE`, `SUPERMARKET_STORE_RE`, `CARWASH_STORE_RE`) cùng danh sách từ ưu tiên gỡ xung đột giữa thực phẩm mua về (`01`) và đồ ăn tại quán (`11`); và (4) phân tách minh bạch hai ngưỡng độ tin cậy.

Phân tích độ chính xác của Luật v8 theo từng mức điểm tin cậy trên **444 món của tập `dev_100`** cho thấy một điểm gãy rất rõ rệt: nhóm các khớp luật yếu dưới `0.80` (gồm khớp từ ghép `0.65`, khớp mờ OCR `0.70`, khớp tiền tố `0.75`) chỉ đạt độ chính xác **`19/30 = 63.3%`** (riêng mức `0.70` chỉ đạt **`8/17 = 47.1%`**), trong khi nhóm các khớp mạnh `>= 0.80` đạt tới **`249/282 = 88.3%`** (chênh lệch **`+25.0%`**). Vì vậy, hệ thống giữ nguyên `THRESHOLD = 0.60` cho chế độ chạy hoàn toàn **Offline (M2)**, đồng thời chốt cổng tin cậy **`HYBRID_RULE_MIN_CONF = 0.80`** cho chế độ **Hybrid (M5)**: mọi mặt hàng khớp bộ nhớ tự học hoặc khớp luật mạnh `>= 0.80` được chốt ngay tại chỗ trong `< 0.3 ms`; chỉ các ca rơi vào `Other` hoặc khớp yếu `< 0.80` mới chuyển sang Gemini `3.5-flash-lite` (đóng gói theo lô 25 món/lần kèm bộ nhớ đệm JSON `llm_cache.json`). Nếu API lỗi hoặc mất mạng, hệ thống tự động giữ lại kết quả luật cục bộ.

### 4.2. Thực nghiệm so sánh 5 mô hình phân loại COICOP (M1–M5)

Để trả lời thuyết phục câu hỏi về lựa chọn kiến trúc tối ưu, nhóm triển khai kịch bản đánh giá thống nhất (`scripts/compare_models.py`) đối chiếu 5 mô hình trên cùng toàn bộ **701 mặt hàng của tập `test_200`** (và kiểm tra chéo trên **617 mặt hàng sạch 0% phơi nhiễm**):

- **M1 (Rule thô):** Chỉ khớp từ khóa nguyên từ tĩnh, không có ngữ cảnh cửa hàng và không có khớp mờ OCR.
- **M2 (Rule v8 Offline):** Bộ luật ngữ cảnh v8 + tách CamelCase + Fuzzy OCR ở ngưỡng `THRESHOLD = 0.60`, 0% API.
- **M3 (Classical ML – TF-IDF + Logistic Regression):** Trích xuất đặc trưng TF-IDF kết hợp n-gram ký tự `(3, 5)`, n-gram từ và ngữ cảnh cửa hàng (`lowercase=False`), huấn luyện `LogisticRegression(class_weight="balanced")` trên `420` dòng non-Other của `dev_100`, áp ngưỡng xác suất `>= 0.60`.
- **M4 (Agent thuần – Pure Gemini):** Gửi 100% mặt hàng (`701/701`) tới `gemini-3.5-flash-lite`, bỏ qua hoàn toàn bộ luật cục bộ.
- **M5 (Proposed Hybrid v8 `gate = 0.80`):** Kết hợp Luật v8 (chốt cục bộ khi `>= 0.80`) + Gemini cho các ca `Other` và khớp yếu `< 0.80` + Bộ nhớ tự học bền vững `learned_rules.json`.

| Mô hình | Accuracy (`701` món) | Bản sạch (`617` món) | SROIE (`220` món) | WildReceipt (`481` món) | Tỷ lệ `Other` *(mục tiêu `< 15%`)* | Macro-F1 *(9 COICOP)* | Tỷ lệ gọi Gemini API |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **M1 – Rule thô** | 34.2% (240/701) | 29.3% | 73.6% | 16.2% | 60.9% | 0.411 | 0% (0) |
| **M2 – Rule v8 (Offline)** | 53.8% (377/701) | 47.8% | **97.7%** | 33.7% | 39.2% | 0.583 | 0% (0) |
| **M3 – TF-IDF + LogReg** *(train 420 dev)* | 27.8% (195/701) | 26.6% | 36.8% | 23.7% | 69.9% | 0.175 | 0% (0) |
| **M4 – Agent thuần (Gemini)** | **88.4% (620/701)** | **88.2%** | 87.7% | **88.8%** | 7.8% | **0.891** | 100% (701) |
| **M5 – Hybrid v8 (`gate = 0.80`)** | **85.9% (602/701)** | **84.3%** | **95.0%** | **81.7%** | **6.7% (ĐẠT)** | **0.880** | **54.2% (380 · -45.8%)** |

[IMAGE:chart_5_models_comparison.png|Hình 1. So sánh hiệu năng 5 mô hình COICOP (M1–M5) trên 200 hóa đơn đa miền (701 mặt hàng)]

Bảng dưới đây trình bày chi tiết F1-Score của từng mô hình trên đủ `9/9` nhóm COICOP (kèm Hình 2 và Hình 3 minh họa sự nhảy vọt trước/sau khi bổ sung tập `dev_100`):

| Mã COICOP | Support | M1 Rule thô | M2 Rule v8 | M3 TF-IDF ML | M5 Hybrid (`0.80`) | M4 Agent thuần |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `01` Thực phẩm | 162 | 0.31 | 0.55 | 0.48 | **0.87** | 0.91 |
| `02` Rượu bia & Thuốc lá | 48 | 0.28 | 0.34 | **0.00** | **0.87** *(Hòa M4)* | 0.87 |
| `03` Quần áo & Giày dép | 35 | 0.44 | 0.76 | **0.00** | **0.86** *(Thắng M4)* | 0.84 |
| `05` Gia dụng & Ngũ kim | 71 | 0.79 | 0.79 | 0.53 | **0.93** *(Thắng M4)* | 0.89 |
| `06` Y tế & Thuốc | 14 | 0.44 | 0.53 | **0.00** | **0.96** | 1.00 |
| `07` Giao thông & Xăng | 11 | 0.00 | 0.50 | **0.00** | **0.78** *(Hòa M4)* | 0.78 |
| `09` Văn phòng phẩm & Giải trí | 34 | 0.65 | 0.68 | 0.16 | **0.89** | 0.94 |
| `11` Nhà hàng & Quán ăn | 267 | 0.41 | 0.67 | 0.40 | **0.87** | 0.92 |
| `13` Chăm sóc cá nhân | 22 | 0.36 | 0.44 | **0.00** | **0.88** *(Thắng M4)* | 0.86 |
| **Macro-F1 (9 nhóm)** | **664** | **0.411** | **0.583** | **0.175** | **0.880** | **0.891** |

[IMAGE:chart_per_class_f1_9_coicop.png|Hình 2. So sánh chỉ số F1-Score trên đủ 9/9 nhóm COICOP của các mô hình M2, M3, M5 và M4]

[IMAGE:chart_before_after_dev100.png|Hình 3. Hiệu quả cải thiện Accuracy trên 200 đơn Test trước (Dev cũ 120 SROIE) và sau khi mở rộng tập dev_100 đa miền]

### 4.3. Phân tích lý do lựa chọn kiến trúc Hybrid M5

Số liệu thực nghiệm chứng minh rõ ràng điểm yếu của từng thái cực đơn lẻ: **M2 (Rule v8)** đạt tới **`97.7%`** trong miền SROIE với chi phí `0` đồng nhưng rớt xuống `33.7%` khi sang ảnh chụp WildReceipt vì từ ngoài từ điển; **M3 (Classical ML)** thất bại nặng ở bài toán ít dữ liệu đa miền (`27.8%`, `Macro-F1 = 0.175`, đạt **`0.00` F1 ở cả 5 nhóm hiếm `02, 03, 06, 07, 13`**; ngay cả khi bỏ ngưỡng chỉ lấy argmax cũng chỉ đạt `48.5%`); còn **M4 (Agent thuần)** tuy đạt trần `88.4%` nhưng tiêu tốn `100%` chi phí API và phụ thuộc hoàn toàn vào dịch vụ đám mây.

Kiến trúc **M5 Hybrid (`HYBRID_RULE_MIN_CONF = 0.80`)** là điểm cân bằng tối ưu nhất để triển khai thực tế nhờ 4 lợi thế chiến lược:

- **Chất lượng tiệm cận trần AI và vượt trội trong miền:** Đạt **`85.9%` Accuracy** (bản sạch `84.3%`) và **`0.880` Macro-F1** (chỉ kém M4 đúng `0.011`), **thắng hoặc hòa M4 ở `5/9` nhóm COICOP** (`02, 03, 05, 07, 13`), vượt M4 tới **`+7.3%`** trên tập SROIE (`95.0%` so với `87.7%`), và kéo tỷ lệ `Other` xuống **`6.7%`** — thấp hơn cả M4 (`7.8%`) và vượt xa mục tiêu `< 15%`.
- **Tối ưu bài toán kinh tế (Unit Economics):** Cắt giảm ngay **`45.8%`** số lượt gọi API trên tập đa miền (và tiết kiệm tới ~95% trên hóa đơn cùng miền); đặc biệt khi kết hợp với `learned_rules.json`, chi phí AI biên của mỗi người dùng sẽ tiếp tục giảm tiến về `0` theo thời gian sử dụng.
- **Khả năng chống sập dịch vụ (Graceful Degradation):** Chính trong quá trình thực hiện đồ án, Google đã ngừng hỗ trợ `gemini-2.5-flash` (trả về lỗi HTTP 404). Khi API gặp sự cố, đổi phiên bản hoặc hết hạn mức miễn phí, M4 thuần sập hoàn toàn về `0%`, trong khi M5 tự động lùi an toàn về Rule v8 + bộ nhớ tự học cục bộ để hệ thống vẫn hoạt động liên tục.
- **Bảo vệ quyền riêng tư và tính giải thích:** Các giao dịch phổ thông (`MILK`, `PANADOL`, `PETROL`) được xử lý hoàn toàn trên máy cục bộ, không cần đẩy 100% lịch sử tiêu dùng lên đám mây, đồng thời mỗi dòng hàng đều hiển thị rõ nguồn dự đoán (`Rule`, `Learned`, `AI`).

### 4.4. Cơ chế bộ nhớ tự học 2 tầng và giao diện Web Review – Edit – Save

Để sản phẩm thực sự học hỏi từ người dùng mà không gây nhiễu dữ liệu, nhóm thiết kế cơ chế bộ nhớ bền vững 2 tầng lưu nguyên tử (atomic write qua tệp `.tmp`) xuống `results/categorizer/learned_rules.json` và tự động nạp lại mỗi khi khởi động máy chủ:

- **Tầng 1 – Khớp nguyên tên đã chuẩn hóa (`LEARNED_RULES`, độ tin cậy `0.85`):** Khi người dùng gán nhãn COICOP cho một món `Other`, hệ thống ghi ánh xạ `normalize_name(item_name) -> category` và kiểm tra tầng này ưu tiên cao nhất ở mọi hóa đơn tiếp theo.
- **Tầng 2 – Học từ khóa đặc trưng ngoài từ điển (`LEARNED_TOKENS`, độ tin cậy `0.70`):** Tự động rút trích các từ khóa OOV dài >= 4 ký tự (như mã hàng `CBD4110` hay thương hiệu `ASAHI`) đi kèm 3 lớp bảo vệ: (1) chặn danh sách `GENERIC_TOKENS` gồm các từ chung chung như `DOUBLE`, `LARGE`, `PACK`, `ITEM`; (2) chỉ kích hoạt khi từ điển chính trả về `Other`; và (3) tự động hủy từ khóa nếu phát hiện cùng một từ bị người dùng sửa sang 2 nhóm COICOP mâu thuẫn nhau. Ngoài ra, hàm `unlearn_correction()` tự động gỡ quy tắc nếu người dùng hoàn tác nhãn về `Other`.

Ở tầng ứng dụng Web (FastAPI + React Cartoon UI trên nhánh `feature/han-frontend-web`, đang được tích hợp cùng hệ thống đăng nhập Google/Supabase và Docker trên nhánh `khoi_application_docker`), nhóm thiết kế luồng UX **Upload -> Review & Edit -> Save**: hóa đơn mới mở ra ở dạng bản nháp (`auto_save: false`) để người dùng xem cảnh báo Guardrail, bổ sung hoặc sửa `Store`, `Date`, `Total` (có đối chiếu tổng món theo thời gian thực), và **chỉ mở dropdown chỉnh sửa cho các mặt hàng dự đoán `Other`** (khóa cứng ở cả giao diện lẫn API `/api/receipts/manual-label` và `/api/receipts/correct`, trả HTTP 400 nếu cố sửa món không phải `Other`). Nhờ cơ chế này, cặp hóa đơn thật mua cách nhau gần 1 tháng tại `MR. D.I.Y.` đã chứng minh trọn vẹn khả năng tự học xuyên hóa đơn: sửa món `DOUBLE EXT BOX 10Y 40/016 CBD4110 *S` từ `Other` sang `05` trên hóa đơn #1 (`X51005757346`, ngày 23/03/2018, `RM 26.10`) và bấm Save; ngay khi nạp hóa đơn #2 hoàn toàn mới (`X51007103641`, ngày 19/04/2018, 5 món, `RM 34.80`), hệ thống tự động nhận diện món đó thuộc nhóm `05` với huy hiệu tím `Learned (learned_rules.json · 0.85)`.

---

## Chương 5: Các khó khăn gặp phải và giải pháp xử lý

### 5.1. Lệch miền dữ liệu giữa hóa đơn Malaysia và ảnh chụp Mỹ

- **Khó khăn:** Khi mở rộng từ tập SROIE (scan phẳng tại Malaysia, dùng chữ `GST/SST` và từ vựng bản địa) sang tập WildReceipt (ảnh chụp thực tế tại Mỹ/Anh, nghiêng, mờ, dùng chữ `TAX`, nhiều từ ghép không khoảng trắng và dấu cách lẫn trong số tiền như `8 . 39`), hiệu năng của cả Guardrail, Item Parser và Categorizer bản cũ đều sụt giảm mạnh.
- **Giải pháp:** Tách riêng `50` hóa đơn WildReceipt vào tập phát triển `dev_100` (kiểm tra `0%` trùng lặp với `test_200`), nâng cấp luật tách CamelCase, sửa lỗi OCR số `0` ngắn, bổ sung từ điển đa miền và luật ngữ cảnh cửa hàng đối xứng cho Categorizer v8; bổ sung bộ xử lý khoảng trắng thập phân cho Item Parser; đồng thời đo đạc và công bố minh bạch kết quả theo từng miền dữ liệu thay vì che giấu sai số.

### 5.2. Ảo giác số học của LLM và sự cố ngừng hỗ trợ mô hình API

- **Khó khăn:** Trong thử nghiệm Item Parser với LLM, có 15 trường hợp mô hình tự suy diễn hoặc cộng gộp ra số tiền không hề tồn tại trên hóa đơn. Bên cạnh đó, ngay trong tuần hoàn thiện đồ án, Google ngừng hỗ trợ mô hình `gemini-2.5-flash` (lỗi HTTP 404), khiến bản gọi API cũ âm thầm rơi về lỗi mà không báo rõ nguyên nhân.
- **Giải pháp:** Xây dựng lớp kiểm duyệt `Arbiter` trong `llm_parser.py` đối chiếu từng số tiền LLM trả về với danh sách số thật in trên bill (chặn đứng 100% các ca bịa số); nâng cấp `llm_fallback.py` sang `gemini-3.5-flash-lite`, bổ sung cơ chế xử lý theo lô 25 món/lần kèm bộ nhớ đệm JSON, ghi nhận lỗi rõ ràng qua `LAST_ERROR`, và đảm bảo cơ chế Graceful Degradation tự lùi về Luật v8 khi API gián đoạn.

### 5.3. Overfitting trên cỡ mẫu nhỏ và kiểm soát rò rỉ dữ liệu

- **Khó khăn:** Báo cáo giữa kỳ ghi nhận Guardrail đạt `100% (8/8)` trên 8 mẫu âm tính nhưng không phản ánh được các tài liệu đối kháng B2B; đồng thời việc chọn tập Test mới từ kho SROIE cũ phát sinh `22/80` đơn từng xuất hiện ở bộ `test v1` giữa kỳ.
- **Giải pháp:** Mở rộng bộ kiểm thử âm tính lên 35 mẫu phân theo 3 tầng độ khó (gồm 7 mẫu Hard Negatives) để trình bày bảng đánh đổi ngưỡng trung thực; viết script kiểm toán tự động `scripts/coverage_audit.py` phát hiện mức phơi nhiễm (`12%`) và báo cáo song song toàn tập `701` món cùng tập con sạch `0%` phơi nhiễm `617` món.

### 5.4. Trải nghiệm sửa hóa đơn thiếu trường và chống học nhầm trong bộ nhớ người dùng

- **Khó khăn:** Trên giao diện ban đầu, tệp OCR thiếu ngày hoặc tổng tiền bị trả lỗi ngay không cho người dùng điền bổ sung, nút Save mới dừng ở bản mô phỏng, và thành phần sửa nhãn `EditableLabel` chỉ lưu tạm trên RAM chưa nối với `learned_rules.json`. Đồng thời, việc học từ khóa tự động tiềm ẩn nguy cơ học nhầm từ chung chung (`DOUBLE`, `PACK`) làm sai lệch hóa đơn khác.
- **Giải pháp:** Bổ sung bộ API `GET / PATCH /api/receipts/{id}` và nâng cấp `POST /api/receipts/save` + `POST /api/receipts/manual-label` lưu thật xuống Workspace và `learned_rules.json`; xây dựng `ReceiptReviewEditor` cho phép sửa `Store/Date/Total` trước khi lưu, khóa chỉ cho gán nhãn món `Other`, và áp dụng 3 lớp bảo vệ (`GENERIC_TOKENS`, hủy từ mâu thuẫn, `unlearn_correction`) đã kiểm chứng qua 13 bài kiểm thử tự động.

---

## Chương 6: Kết quả kiểm thử, phân công công việc và hướng phát triển

### 6.1. Tổng hợp kết quả kiểm thử tự động và kiểm thử tích hợp

Nhóm triển khai kiểm thử tự động bằng `pytest` kết hợp pre-commit hook bảo vệ nhánh ghép và kiểm thử build giao diện bằng `vite build`, đạt tổng cộng **461 bài kiểm thử PASS 100%** cùng kết quả kiểm thử tích hợp end-to-end như sau:

- **Kiểm thử đơn vị toàn Pipeline lõi (`tam-ghep`):** `417 passed, 20 subtests passed` bao phủ đầy đủ `Loader`, `Normalizer`, `Schema`, `Semantic Splitter`, `Guardrail`, `Header/Footer`, `Item Parser`, `Arithmetic Checker`, `Categorizer v8`, `Hybrid Gate 0.80`, `Compare Models` và `Persistent Memory`.
- **Kiểm thử Backend API & Bộ nhớ bền vững (`feature/han-frontend-web`):** `44 passed` bao gồm xác thực (`test_auth.py`), Guardrail upload (`test_receipt_guardrail.py`), luật chỉ sửa `Other` (`test_manual_label.py`), lưu bền vững qua khởi động lại (`test_learned_persistence.py`), và luồng đầy đủ Review -> Edit trường thiếu -> Save -> tự học xuyên hóa đơn thật `X51005757346 -> X51007103641` (`test_review_edit_and_learn.py`).
- **Kiểm thử giao diện sản xuất (`frontend/`):** `npm run build` (`vite build`) biên dịch thành công 59 mô-đun trong `560 ms` với 0 lỗi cú pháp hay phụ thuộc.
- **Kiểm thử tích hợp End-to-End trên Web App:**
  - Kịch bản 1 (Guardrail chặn rác): Tải `neg_01_restaurant_menu` -> hiển thị `REJECTED (3/8)`, liệt kê lý do thiếu `TOTAL`/mặt hàng và khóa nút Save. **Đạt.**
  - Kịch bản 2 (Review & sửa thông tin thiếu): Tải bản nháp thiếu ngày/tổng -> hiển thị cảnh báo `Missing`, nhập `date` đúng chuẩn `YYYY-MM-DD` và đồng bộ tổng -> trạng thái chuyển từ `NEEDS_REVIEW` sang `OK` và lưu thành công vào Workspace. **Đạt.**
  - Kịch bản 3 (Tự học xuyên hóa đơn qua `learned_rules.json`): Sửa `DOUBLE EXT BOX...` (`Other` -> `05`) trên `X51005757346`, tổng tiền bảo toàn `2610 = 2610` cents; nạp tiếp hóa đơn mới `X51007103641` -> tự nhận nhóm `05` với huy hiệu `Learned (0.85)`. **Đạt.**
  - Kịch bản 4 (Báo cáo đối chiếu trên Web): Trang `ReportsPage` hiển thị đồng bộ đủ 3 bảng thực nghiệm thật (Guardrail 35 mẫu, Hybrid Item Parser, 5 Model COICOP `Dev 100`). **Đạt.**

### 6.2. Bảng phân công công việc trong nhóm

| STT | MSSV | Họ và tên | Công việc phụ trách | Mức độ hoàn thành |
| :---: | :---: | :--- | :--- | :---: |
| 1 | 20127212 | Dương Minh Anh Khôi | Xây dựng mô-đun `semantic_splitter` (gom cụm tọa độ dòng, phân vùng `HEADER/BODY/FOOTER`) và `header_footer/extractor.py` (trích xuất cửa hàng, ngày tháng, tổng tiền > 90%). Xây dựng kiến trúc ứng dụng Full-stack tích hợp xác thực Google/Supabase, thiết kế lại giao diện `Budgets` & `Login` theo Cartoon UI và đóng gói Docker. | 100% |
| 2 | 25127180 | Nguyễn Phương Anh | Xây dựng mô-đun `loader`, `normalizer`, hợp đồng `schema`, khung điều phối `pipeline` 7 bước và tài liệu `RUN_GUIDE.md`. Xây dựng bộ dữ liệu gán nhãn thủ công đa miền `test_200` (200 hóa đơn) và `dev_100` (100 hóa đơn). Chốt kiểm thử toàn repo và đảm nhận Thuyết trình Phần 1. | 100% |
| 3 | 25127240 | Hiếu Anh Thư | Thiết kế và phát triển mô-đun phân loại COICOP (`categorizer.py` v8, `llm_fallback.py`, `correction.py`), cơ chế bộ nhớ tự học 2 tầng bền vững `learned_rules.json` và cổng tin cậy `HYBRID_RULE_MIN_CONF = 0.80`. Xây dựng script kiểm toán độ phủ, so sánh 5 mô hình (`M1–M5`), 27 mẫu held-out negative Guardrail, sinh 3 biểu đồ chuẩn và triển khai tính năng UX Review/Edit/Save + chỉ sửa `Other` trên Web. | 100% |
| 4 | 25127318 | Huỳnh Thị Thanh Hà | Xây dựng bộ tách mặt hàng `item_parser` (`parser.py`, bộ lọc dòng nhiễu `F-03`, `checker.py`, `arithmetic.py`) và kiến trúc `Hybrid LLM Parser` có lớp `Arbiter` chống ảo giác số học. Phối hợp gán nhãn bộ `test_200` / `dev_100`, đánh giá Rule vs. Hybrid trên 200 đơn Test và đảm nhận Thuyết trình Phần 2. | 100% |
| 5 | 25127324 | Nguyễn Ngọc Gia Hân | Phụ trách giao diện `DashboardPage`, `ReportsPage` (tích hợp đồng bộ cả 3 bảng benchmark Guardrail, Item Parser và 5 Model COICOP `Dev 100`), cơ chế `EditableLabel`, đánh giá tổng hợp toàn dự án, hoàn thiện bộ Slide trình chiếu và đảm nhận Thuyết trình Phần 3. | 100% |
| 6 | 25127433 | Lê Hà Nguyên | Xây dựng mô-đun `guardrail/checker.py` chấm điểm 8 tiêu chí, triển khai bộ đánh giá Milestone 1 trên `200` đơn Test + `35` mẫu Negative qua 5 mức ngưỡng. Thiết kế lại giao diện `AllReceiptsPage` và `AddReceiptPage` theo Cartoon UI và đảm nhận điều phối kỹ thuật (Operator) khi Demo. | 100% |

### 6.3. Kết luận và hướng phát triển

Đồ án **Smart Receipt** đã giải quyết trọn vẹn bài toán trích xuất và phân loại hóa đơn OCR thực tế theo tinh thần tư duy tính toán: phân rã thành 7 bước có hợp đồng dữ liệu chặt chẽ, bảo đảm chính xác số học bằng `int cents` và lớp `Arbiter` chặn AI bịa số, chứng minh bằng thực nghiệm đa miền trên `200` hóa đơn (`701` món, `9/9` nhóm COICOP) rằng kiến trúc **Hybrid M5 (`85.9%`, Macro-F1 `0.880`, `Other 6.7%`, tiết kiệm `45.8%` API)** vượt trội hơn hẳn về tính kinh tế, độ ổn định và khả năng ứng dụng so với các mô hình đơn lẻ, đồng thời hiện thực hóa bộ nhớ tự học bền vững xuyên hóa đơn trên giao diện web thân thiện.

Trong giai đoạn phát triển tiếp theo, hệ thống sẽ tập trung vào ba hướng nâng cấp chính: (1) bổ sung tầng lọc ngữ nghĩa cho Guardrail nhằm chặn các chứng từ B2B đối kháng (`QUOTATION`, `PRO-FORMA`, `PURCHASE ORDER`, `ESTIMATE`) và hỗ trợ nhãn thuế `TAX` cùng khoảng trắng thập phân của hóa đơn Mỹ; (2) hoàn thiện đồng bộ lưu trữ hóa đơn và quy tắc tự học theo từng tài khoản người dùng trên nền tảng Supabase + Docker; và (3) mở rộng thêm kênh phản hồi nhẹ cho phép người dùng báo lỗi phân loại đối với cả các mặt hàng ngoài nhóm `Other` mà không làm ảnh hưởng đến độ chính xác của từ điển gốc.
