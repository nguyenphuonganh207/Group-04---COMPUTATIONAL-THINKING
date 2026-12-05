# KỊCH BẢN THUYẾT TRÌNH FINAL 5 PHÚT — PHONG CÁCH GỌI VỐN STARTUP (DEMO-FIRST)

**Dự án:** Smart Receipt – Group 04 (Computational Thinking)  
**Cấu trúc:** Mở màn Hook (25s) -> **Live Demo 3 lớp: Tính năng -> Cách sử dụng -> Cơ chế vận hành (2p20s)** -> **Slide kiểm chứng đa miền, So sánh 5 Model & Vì sao chọn Hybrid (2p05s)**  
**Tổng thời lượng:** **4 phút 50 giây** *(chừa 10 giây đệm chuyển màn hình để không bao giờ lố 5:00)*  
**Phân vai đề xuất:**
* **Người 1 – Phương Anh (0:00 – 1:15 · 75s):** Startup Hook + Live Demo Màn 1 (Guardrail chặn rác) & Màn 2 (Upload -> Review/Sửa hóa đơn -> Cơ chế Pipeline 7 bước & Arbiter chống bịa số).
* **Người 2 – Hà (1:15 – 2:45 · 90s):** Live Demo Màn 3 (Đỉnh cao: chỉ sửa `Other` 1 lần -> tự học xuyên hóa đơn `X51005757346` -> `X51007103641` qua `learned_rules.json` -> Save & Dashboard -> Cơ chế bộ nhớ 2 tầng).
* **Người 3 – Hân (2:45 – 4:50 · 125s):** Chuyển Slide -> Độ phủ 200 đơn & số liệu trung thực toàn pipeline -> **So sánh 5 Model (`M1–M5`)** -> **4 lý do "chốt đơn" chọn Hybrid** -> Closing Pitch gọi vốn (treo Slide cuối cho Q&A).
* **Trực máy (Operator) – Nguyên:** Chạy sẵn Web App (`feature/han-frontend-web` mới nhất `2f95677`) và bộ Slide (4 slide gọn sắc) trên 2 tab sát nhau (`Alt+Tab` / `Ctrl+Tab`).

*(Ghi chú: Nếu nhóm chỉ để 1 hoặc 2 người thuyết trình, vẫn đọc liền mạch theo đúng 5 mốc thời gian dưới đây mà không cần sửa bố cục!)*

---

## 1. Bảng Điều Phối Thời Gian & Màn Hình (4:50)

| Mốc giờ | Thời lượng | Phần trình bày | Màn hình chiếu | Thao tác của Nguyên (Operator) |
| :---: | :---: | :--- | :--- | :--- |
| **0:00 – 0:25** | 25s | **Startup Hook:** Nỗi đau thật & Lời hứa sản phẩm | **Web App** (mở sẵn trang **Add new receipt** sáng đẹp) | Giữ nguyên màn hình Web App (không cần Slide mở đầu rườm rà — vào thẳng sản phẩm!). |
| **0:25 – 0:50** | 25s | **Demo Màn 1 — Guardrail (Chặn rác):** Tính năng -> Cách dùng -> Cơ chế | Web: `Add new receipt` | Click mẫu **`neg_01_restaurant_menu`** -> hiện ngay badge hồng **`REJECTED (3/8)`** & nút Save bị khóa. |
| **0:50 – 1:35** | 45s | **Demo Màn 2 — Review & Sửa thông tin hóa đơn:** Tính năng -> Cách dùng -> Cơ chế | Web: `Add new receipt` | Click mẫu **`Demo Tự học #1 (X51005757346)`** -> lia chuột vào ô **Store / Date / Total** (có đối chiếu `Items total · Matches!`), bấm mở nhanh **View raw OCR lines** 3 giây rồi đóng lại. |
| **1:35 – 2:45** | 70s | **Demo Màn 3 — Chỉ sửa `Other` 1 lần -> Tự học xuyên đơn (`learned_rules.json`) -> Save:** Tính năng -> Cách dùng -> Cơ chế | Web: `Add new receipt` -> `All receipts` / `Dashboard` | 1) Chỉ vào dòng khóa *Auto · Locked* và dòng vàng **`Other`** (`DOUBLE EXT BOX...`).<br>2) Chọn **`[05] Furnishings...`** -> chỉ vào `learned_rules.json: +1` -> bấm **Save receipt**.<br>3) Bấm nút tím **`→ Test Receipt #2 (X51007103641)`** -> chỉ vào huy hiệu tím **`Learned (learned_rules.json · 0.85)`**!<br>4) Click nhanh tab **All receipts** (5s) thấy hóa đơn vừa lưu. |
| **2:45 – 3:15** | 30s | **Slide 1 — Thử lửa trên dữ liệu thật:** Độ phủ 200 đơn (`9/9` COICOP) + Guardrail 35 Neg + Parser Hybrid | **Slide 1** (`Ctrl+Tab` sang Slide) | Chuyển sang Slide 1 (bảng độ phủ `5/9 -> 9/9` + số liệu thực nghiệm Guardrail & Item Parser). |
| **3:15 – 4:25** | 70s | **Slide 2 & Slide 3 — So sánh 5 Model (`M1–M5`) & Vì sao chọn Hybrid** | **Slide 2** (2 biểu đồ 5 Model + F1 9 nhóm) -> **Slide 3** (4 trụ cột Unit Economics của Hybrid) | Chiếu Slide 2 (40s: phân tích M1, M2, M3, M4 vs M5 + cổng `0.80`) -> Slide 3 (30s: 4 lý do chọn Hybrid). |
| **4:25 – 4:50** | 25s | **Slide 4 — Closing Pitch (Chốt gọi vốn & Treo Q&A)** | **Slide 4** (Executive Summary 4 con số vàng) | Giữ nguyên Slide 4 suốt phần hỏi đáp. |

---

## 2. Kịch Bản Lời Thoại Chi Tiết (Chuẩn Nhịp Pitch Gọi Vốn)

> **Mẹo diễn đạt kiểu Startup Pitch:**
> - **Nói chắc, nhịp nhanh vừa phải (~140 từ/phút), không đọc slide, mắt nhìn thẳng thầy/hội đồng.**
> - **Mỗi tính năng Demo luôn đi đủ 3 nhịp:** *Đây là gì (Tính năng)* -> *Người dùng bấm ra sao (Cách sử dụng)* -> *Bên dưới máy chạy thế nào (Cơ chế vận hành)*.
> - **Giọng tự tin nhưng trung thực tuyệt đối với số liệu** — nhà đầu tư và giảng viên thích nhất đội hiểu rõ giới hạn của chính mình và biết cách xử lý nó.

---

### PHẦN 1: STARTUP HOOK & LIVE DEMO (0:00 – 2:45)

#### [0:00 – 0:25] Startup Hook — Phương Anh *(Màn hình đang mở sẵn Web App `Add new receipt`)*
> "Chào thầy và cả lớp. Thử tưởng tượng mỗi tháng bạn có hàng chục hóa đơn — tờ thì nhăn, mờ, tờ thì ghi tắt tên món khó hiểu, thậm chí người dùng chụp nhầm cả menu hay bảng báo giá.
>
> Các app ghi chép chi tiêu hiện nay mắc kẹt ở hai thái cực: **dùng AI thuần thì đốt tiền API và rất hay bịa số**; còn **dùng bộ luật cứng thì gãy ngay khi gặp hóa đơn lạ**, bắt người dùng phải sửa đi sửa lại cùng một món.
>
> Chúng em là **Nhóm 04 với Smart Receipt** — giải pháp biến dữ liệu OCR lộn xộn thành báo cáo chi tiêu **chuẩn xác đến từng xu, chống bịa số, tiết kiệm gần một nửa chi phí AI và tự học vĩnh viễn sau đúng một lần chạm**. Thay vì kể lý thuyết, mời thầy xem sản phẩm chạy trực tiếp ngay bây giờ."

---

#### [0:25 – 0:50] Demo Màn 1: Guardrail "Người gác cổng chống rác" — Phương Anh
*(Nguyên click mẫu **`neg_01_restaurant_menu`**)*
> "**Tính năng đầu tiên là Guardrail — bộ lọc chống rác đầu vào.**
>
> *Cách dùng rất đơn giản:* người dùng kéo thả file hóa đơn vào đây. Giả sử họ tải nhầm một **tờ thực đơn nhà hàng**. Ngay lập tức trong chưa tới 1 mili-giây, màn hình bật thẻ đỏ **`REJECTED (3/8)`**, liệt kê rõ lý do thiếu tổng tiền/dòng hàng và **khóa luôn nút Save** — đảm bảo dữ liệu bẩn không bao giờ lọt vào sổ chi tiêu.
>
> *Cơ chế vận hành bên dưới:* thay vì gọi AI tốn tiền chỉ để hỏi 'đây có phải hóa đơn không', Stage 3 Guardrail chấm điểm bằng chứng cấu trúc theo thang 8 điểm — dòng `TOTAL` (+3), cột giá căn lề phải (+3), ngày tháng (+1) và từ khóa thuế (+1) — chỉ cho qua khi đạt ngưỡng tối thiểu `5/8`."

---

#### [0:50 – 1:35] Demo Màn 2: Trích xuất, Review & Sửa thông tin hóa đơn — Phương Anh
*(Nguyên click mẫu **`Demo Tự học #1: X51005757346 – MR. D.I.Y.`** -> lia chuột qua các ô Store, Date, Total, bấm nhanh **View raw OCR lines** 3 giây)*
> "**Tính năng thứ hai là trích xuất tự động kèm màn hình Review – Chỉnh sửa trước khi lưu.**
>
> *Cách sử dụng:* khi tải một hóa đơn thật — đây là tờ bill **MR. D.I.Y. ngày 23/03/2018** — hệ thống mở ra ở dạng bản nháp (*Unsaved draft*). Người dùng nhìn thấy ngay tên cửa hàng, ngày mua, tổng tiền **`$26.10`** khớp tuyệt đối với tổng từng dòng hàng (*Matches!*). Nếu hóa đơn thực tế bị mờ mất ngày hay tổng tiền, ô đó tự tô vàng báo `Missing` để người dùng điền bổ sung hoặc bấm 1 nút đồng bộ tổng, rồi mới xác nhận lưu.
>
> *Cơ chế vận hành bên dưới* là một **Pipeline 7 bước khép kín**: văn bản OCR được chuẩn hóa, tách thành 3 vùng `Header / Body / Footer`, rồi đi qua **Hybrid Item Parser**. Bộ luật chạy trước để tối ưu tốc độ; chỉ khi lệch số học mới gọi LLM hỗ trợ — nhưng có lớp **Arbiter kiểm duyệt bắt buộc: chỉ chấp nhận những con số thật sự in trên hóa đơn, chặn đứng tình trạng AI bịa số**. Toàn bộ tiền tệ được lưu dưới dạng **số nguyên cent (`int`)** để loại bỏ hoàn toàn sai số làm tròn.
>
> Tiếp theo, Hà sẽ trình diễn tính năng ăn tiền nhất của Smart Receipt: **tự phân loại COICOP và ghi nhớ hành vi người dùng xuyên hóa đơn**."

---

#### [1:35 – 2:45] Demo Màn 3: Chỉ sửa `Other` -> Tự học xuyên hóa đơn (`learned_rules.json`) -> Save — Hà
*(Nguyên chỉ chuột vào bảng mặt hàng của `X51005757346` -> mở dropdown vàng ở món `DOUBLE EXT BOX...` -> chọn `[05]` -> bấm **Save receipt** -> bấm nút tím **`→ Test Receipt #2 (X51007103641)`** -> mở nhanh tab **All receipts**)*
> "Cảm ơn Phương Anh. **Tính năng thứ ba — cũng là điểm giữ chân người dùng của chúng em — là phân loại chi tiêu chuẩn COICOP kết hợp Bộ nhớ tự học bền vững.**
>
> *Về trải nghiệm sử dụng*, chúng em cố tình thiết kế cực kỳ tối giản: những món máy đã chắc chắn sẽ được **khóa tự động** để người dùng không bị rối mắt. **Chỉ duy nhất những món lạ rơi vào nhóm `Other`** mới bật khung chọn màu vàng — ví dụ ổ cắm điện `DOUBLE EXT BOX` với mã hàng lạ trên hóa đơn này. Người dùng chọn đúng một lần sang nhóm **`[05] Gia dụng & Ngũ kim`**. Thầy nhìn thấy ngay hai điều: tổng tiền vẫn bảo toàn tuyệt đối **`$26.10`**, và bộ đếm **`learned_rules.json`** lập tức nhảy lên `+1`. Chúng em bấm **Save receipt** để chốt vào Workspace.
>
> *Và đây là điều khiến Smart Receipt thông minh hơn sau mỗi hóa đơn.* Một tháng sau — ngày **19/04/2018** — người dùng đi mua một tờ bill **MR. D.I.Y. hoàn toàn mới** gồm 5 món khác nhau, tổng **`$34.80`** *(Nguyên bấm nút chuyển sang Hóa đơn #2 `X51007103641`)*. Ngay khi nạp vào, món `DOUBLE EXT BOX` lập tức hiện **huy hiệu tím `Learned (learned_rules.json · 0.85) -> [05]`**. Người dùng không bao giờ phải dạy máy lần thứ hai — ngay cả khi tắt server bật lại. Và toàn bộ dữ liệu vừa lưu đều đồng bộ ngay sang trang **All receipts** và **Dashboard** để xem lại hoặc chỉnh sửa bất cứ lúc nào.
>
> *Cơ chế vận hành bên dưới* là **bộ nhớ tự học 2 tầng** ghi nguyên tử xuống ổ cứng `learned_rules.json`: tầng 1 nhớ nguyên tên chuẩn hóa với độ tin cậy `0.85`; tầng 2 tự tách từ khóa đặc trưng ngoài từ điển (`0.70`) kèm 3 lớp bảo vệ — chặn từ chung chung như `DOUBLE/LARGE` và tự hủy nếu phát hiện mâu thuẫn nhóm.
>
> Demo chạy mượt là điều kiện cần — nhưng với tư cách một sản phẩm nghiêm túc, chúng em đã đem hệ thống ra 'thử lửa' trên dữ liệu thực tế khắc nghiệt nhất. Mời Hân trình bày phần kiểm chứng và so sánh 5 mô hình."

---

### PHẦN 2: SLIDE KIỂM CHỨNG, SO SÁNH 5 MODEL & LÝ DO CHỌN HYBRID (2:45 – 4:50)

#### [2:45 – 3:15] Slide 1: Giải quyết triệt để độ phủ & Kiểm chứng trung thực toàn Pipeline — Hân
*(Nguyên chuyển `Ctrl+Tab` sang **Slide 1**: Bảng độ phủ `80 -> 200 đơn` + Kết quả Guardrail 35 mẫu & Item Parser Hybrid)*
> "Cảm ơn Hà. Ở giữa kỳ, thầy chỉ ra 2 lỗ hổng chí mạng: tập test cũ 80 đơn bị khuyết `4/9` nhóm COICOP, và con số Guardrail `100%` trên 8 mẫu là quá lạc quan.
>
> Để giải quyết tận gốc, nhóm đã xây dựng lại **Bộ Test 200 hóa đơn đa miền** gồm `80` hóa đơn Malaysia (SROIE) và `120` ảnh chụp thực tế tại Mỹ (WildReceipt) — tổng **`701` mặt hàng trên `163` cửa hàng, phủ đủ `100%` cả `9/9` nhóm COICOP**, đồng thời tách riêng `50` đơn WildReceipt mới vào tập `dev` với **0% trùng lặp** để không bao giờ rò rỉ dữ liệu.
>
> Trên bài test khắc nghiệt này, chúng em báo cáo số liệu trung thực thay vì tô hồng:
> - **Guardrail** được thử thách trên **35 mẫu âm tính** (có 7 mẫu đối kháng như Báo giá B2B, Đơn đặt hàng): tại ngưỡng `5/8` đạt **`100%` Recall trên SROIE (`80/80`)**, nhưng tụt xuống `32.5%` trên WildReceipt và chặn `62.86%` mẫu giả — giúp nhóm chỉ điểm chính xác bài toán *Domain Shift* (`TAX` vs `GST`) và các chứng từ B2B giống hệt bố cục hóa đơn.
> - **Item Parser Hybrid** nâng tỷ lệ chuẩn số học trên SROIE từ **`77.5% -> 82.5%`**, tăng gần gấp đôi **Strict F1 (`14.7% -> 28.4%`)**, trong khi `45.5%` hóa đơn không cần gọi LLM và **Arbiter chặn an toàn 15 ca AI bịa số**."

---

#### [3:15 – 4:25] Slide 2 & Slide 3: So sánh 5 Mô hình COICOP (`M1–M5`) & Vì sao chọn Hybrid — Hân
*(Nguyên chiếu **Slide 2** — chèn 2 biểu đồ `chart_5_models_comparison.png` & `chart_per_class_f1_9_coicop.png` -> sau 40 giây chuyển **Slide 3** — 4 trụ cột chọn Hybrid)*
> "Và đây là câu hỏi quan trọng nhất với bất kỳ nhà đầu tư hay hội đồng kỹ thuật nào: **tại khâu phân loại chi tiêu COICOP, giữa Luật, Học máy cổ điển, Agent AI thuần và Hybrid — đâu là kiến trúc đáng triển khai nhất?**
>
> Nhóm đã đối chiếu sòng phẳng **5 mô hình** trên toàn bộ `701` món hàng *(và kiểm tra chéo trên bản sạch 0% phơi nhiễm `617` món, kết quả giữ nguyên xu hướng)*:
> - **M1 (Rule thô)** chỉ đạt **`34.2%`** vì gãy ngay khi gặp từ đa nghĩa và lỗi OCR.
> - **M2 (Rule v8 Offline)** đạt kỷ lục **`97.7%`** trên hóa đơn trong miền SROIE với **0 đồng chi phí**, đánh bại cả AI thuần (`87.7%`). Nhưng khi bước sang ảnh chụp WildReceipt ở Mỹ, M2 tụt xuống `33.7%` (tổng **`53.8%`**) vì không biết từ vựng mới.
> - **M3 (Classical ML – TF-IDF + Logistic Regression)** chỉ đạt **`27.8%`**, `Macro-F1 = 0.175`, và **đạt `0.00` F1 ở cả 5 nhóm hiếm `02, 03, 06, 07, 13`** — chứng minh khi dữ liệu gán nhãn ít và đa miền, ML cổ điển không thể gánh nổi.
> - **M4 (Agent thuần – Gemini `3.5-flash-lite`)** đạt trần độ chính xác **`88.4%`** (`Macro-F1 = 0.891`), xử lý rất tốt từ lạ tiếng Anh — **nhưng** đốt **100% chi phí API** (`701/701` món), thua ngược Rule v8 trên SROIE (`87.7%` vs `97.7%`), và có rủi ro kinh doanh chí mạng: **sập hoàn toàn về `0%` nếu API lỗi hay hết quota**.
>
> *(Chuyển **Slide 3**: Kiến trúc cổng `0.80` & 4 lý do chọn Hybrid)*
>
> Từ tập `dev_100` (`100` đơn đa miền, `444` món), chúng em phát hiện một quy luật vàng: các khớp luật yếu dưới `0.80` chỉ đúng `63.3%`, trong khi khớp mạnh `>= 0.80` đúng tới **`88.3%`** (`+25%`). Vì vậy nhóm thiết kế kiến trúc **M5 Hybrid với cổng tin cậy `0.80`**: món nào luật chắc chắn `>= 0.80` hoặc đã có trong `learned_rules.json` thì xử lý tức thì tại chỗ; chỉ các ca `Other` hoặc khớp yếu mới chuyển lên Gemini.
>
> Kết quả chứng minh **Hybrid là điểm tối ưu duy nhất cho sản phẩm thực tế** vì **4 lý do**:
> 1. **Sức mạnh ngang trần AI:** Đạt **`85.9%` Accuracy** và **`0.880` Macro-F1** — chỉ kém Agent thuần đúng `0.011`, **thắng hoặc hòa Agent thuần ở 5 trên 9 nhóm COICOP**, vượt Agent thuần **`+7.3%` trên SROIE (`95.0%`)**, và kéo tỷ lệ `Other` xuống **`6.7%`** — thấp hơn cả Agent thuần (`7.8%`).
> 2. **Tối ưu bài toán kinh tế (Unit Economics):** Cắt giảm ngay **`45.8%` lượt gọi API** trên tập đa miền (và tiết kiệm tới ~95% trong miền) — đặc biệt nhờ `learned_rules.json`, **người dùng càng dùng lâu, chi phí AI càng tiến về 0**.
> 3. **Khả năng sống sót (Graceful Degradation):** Ngay trong tuần này Google vừa ngừng `gemini-2.5-flash` (lỗi 404). Khi API gặp sự cố, Agent thuần chết trắng, còn Hybrid tự lùi êm về Rule v8 + Bộ nhớ cục bộ chạy offline bình thường.
> 4. **Quyền riêng tư:** Không phải gửi 100% lịch sử mua sắm nhạy cảm của người dùng lên đám mây."

---

#### [4:25 – 4:50] Slide 4: Closing Pitch — Hân *(Treo Slide 4 suốt phần Q&A)*
> "Tóm lại, Smart Receipt không chạy theo trào lưu nhét LLM vào mọi chỗ. Chúng em dùng **kỹ thuật phần mềm chuẩn xác** để bảo vệ từng xu tiền và chặn rác đầu vào, dùng **Hybrid AI có cổng kiểm soát** để giảm một nửa chi phí mà vẫn giữ chất lượng ngang trần, và dùng **bộ nhớ tự học bền vững** để sản phẩm thông minh hơn theo từng người dùng — toàn bộ được bảo chứng bởi **461 test tự động PASS 100%** *(417 test lõi + 44 test Web/Persistence)*.
>
> Smart Receipt đã sẵn sàng để mở rộng sang đa người dùng trên Supabase và nâng cấp Guardrail ngữ nghĩa. Cảm ơn thầy và các bạn đã lắng nghe — nhóm em rất mong nhận được câu hỏi phản biện!"

---

## 3. Thiết Kế Bộ 4 Slide Cực Gọn (Không Chữ Thừa — Đúng Chuẩn Pitch)

| Slide | Tiêu đề lớn | Visual chính (chiếm 70% slide) | 3 gạch đầu dòng tối đa |
| :---: | :--- | :--- | :--- |
| **Slide 1** *(2:45)* | **Thử lửa đa miền: 200 Hóa đơn & 35 Mẫu giả** | Biểu đồ cột so độ phủ `80 cũ (5/9)` -> `200 mới (9/9 COICOP)` + 2 thẻ nhỏ số liệu Guardrail & Item Parser | • `701` món, `163` cửa hàng, `0%` trùng Dev/Test<br>• Guardrail (`5/8`): SROIE `100%`, trung thực `62.86%` Spec / `6` Hard B2B<br>• Parser Hybrid: Strict F1 `14.7% -> 28.4%`, chặn `15` ca AI bịa số |
| **Slide 2** *(3:15)* | **Đối đầu 5 Mô hình COICOP trên 701 mặt hàng** | Chèn 2 hình PNG sẵn có:<br>1) `chart_5_models_comparison.png`<br>2) `chart_per_class_f1_9_coicop.png` | • M2 Rule v8: **`97.7%`** SROIE (`$0`), yếu ở WildReceipt (`33.7%`)<br>• M3 Classical ML: `27.8%`, **`0.00` F1** ở 5 nhóm hiếm `02, 03, 06, 07, 13`<br>• **M5 Hybrid (`gate=0.80`)**: **`85.9%`**, Macro-F1 **`0.880`** (thắng/hòa M4 ở `5/9` nhóm) |
| **Slide 3** *(3:55)* | **Vì sao Smart Receipt chọn Kiến trúc Hybrid?** | Sơ đồ 1 dòng: `Rule v8 (>=0.80) / learned_rules.json` (45.8% miễn phí) + `Gemini` (54.2% ca khó) -> `Graceful Fallback` | • **Tiết kiệm `45.8%` API ngay hôm nay** — càng dùng càng rẻ nhờ `learned_rules.json`<br>• **`Other 6.7%` < Agent thuần `7.8%`**, thắng M4 `+7.3%` trên SROIE<br>• **Không bao giờ chết trắng** khi API sập (`gemini-2.5-flash` 404) + bảo vệ riêng tư |
| **Slide 4** *(4:25, Treo Q&A)* | **Smart Receipt — Ready to Scale** | 4 KPI Card kiểu Cartoon UI:<br>`9/9 COICOP` · `85.9% / -45.8% API` · `1-Click Learn` · `461 Tests PASS` | • **Kinh tế & Tin cậy:** Chuẩn tiền `int cents`, Arbiter chống bịa số<br>• **Cá nhân hóa:** Bộ nhớ 2 tầng lưu bền vững `learned_rules.json`<br>• **Lộ trình tiếp:** Guardrail ngữ nghĩa (`TAX`/Quotation) & Supabase Sync |

---

## 4. Bộ Câu Trả Lời Q&A "Sắc Như Dao" (Chuẩn Bị Cho Hội Đồng)

1. **Thầy hỏi:** *"Agent thuần M4 (`88.4%`) cao hơn M5 Hybrid (`85.9%`) `2.5%` — sao không dùng luôn M4?"*
   - **Đáp 30 giây:** *"Độ chênh chỉ `2.5%` Accuracy và `0.011` Macro-F1, nhưng đổi lại Hybrid **giảm `45.8%` chi phí API**, **thắng ngược M4 `+7.3%` trên hóa đơn SROIE (`95.0%` vs `87.7%`)**, **thắng/hòa ở `5/9` nhóm COICOP**, có tỷ lệ `Other` thấp hơn M4 (`6.7%` vs `7.8%`), và quan trọng nhất là **không chết trắng khi API sập** — chính tuần này Google tắt `gemini-2.5-flash`, nếu dùng M4 thuần thì sản phẩm chết hoàn toàn."*
2. **Thầy hỏi:** *"Con số cổng `0.80` các em lấy từ đâu, có nhìn tập Test để chỉnh không?"*
   - **Đáp 20 giây:** *"Tuyệt đối không nhìn Test ạ. Trên tập phát triển `dev_100` (`444` món), chúng em đo độ chính xác theo từng mức confidence thì thấy khớp yếu `< 0.80` chỉ đúng `63.3%` (riêng mức `0.70` chỉ `47.1%`), còn khớp mạnh `>= 0.80` đúng tới `88.3%`. Vì vậy nhóm giữ `0.60` cho bản Offline và đặt cổng `0.80` cho Hybrid."*
3. **Thầy hỏi:** *"Nếu người dùng sửa nhầm 1 món `Other` hoặc gặp từ chung chung như `DOUBLE` thì `learned_rules.json` có học sai lan sang hóa đơn khác không?"*
   - **Đáp 20 giây:** *"Có 3 lớp bảo vệ đã kiểm thử tự động ạ: (1) chỉ cho sửa món `Other`, (2) tầng học từ khóa OOV chặn toàn bộ `GENERIC_TOKENS` (`DOUBLE`, `LARGE`, `PACK`...) và chỉ chạy khi từ điển gốc trả `Other`, (3) nếu cùng 1 từ khóa bị sửa sang 2 nhóm khác nhau thì tự hủy, còn nếu người dùng bấm hoàn tác về `Other` thì hệ thống gọi `unlearn_correction()` gỡ ngay khỏi `learned_rules.json`."*
4. **Thầy hỏi:** *"Vì sao chỉ cho người dùng sửa danh mục của món `Other`, còn món máy đoán sai nhóm khác thì sao?"*
   - **Đáp 20 giây:** *"Ở giai đoạn MVP, chúng em khóa các món máy tự tin cao để tối ưu UX (tránh người dùng phải rà lại hàng chục dòng và tránh làm nhiễu `learned_rules.json` bằng sửa nhầm), đồng thời tập trung vòng lặp Human-in-the-loop vào đúng phần máy không chắc (`Other` — chiếm `6.7%`). Ở bản thương mại mở rộng, có thể thêm nút 'Báo lỗi phân loại' riêng để ghi nhận phản hồi mà không ghi đè quy tắc gốc ngay lập tức."*
5. **Thầy hỏi:** *"Vì sao Guardrail rớt mạnh trên WildReceipt (`32.5%`) và lọt 6 mẫu Hard Negatives B2B?"*
   - **Đáp 25 giây:** *"Chúng em cố tình báo cáo trung thực thay vì che lỗi. Trên WildReceipt (ảnh chụp hóa đơn Mỹ), có 3 nguyên nhân đo được: dùng chữ `TAX` thay vì `GST/SST`, lỗi OCR chèn dấu cách vào giá tiền (`8 . 39`), và ảnh chụp nghiêng/mờ. Còn 6 mẫu B2B (*Quotation, Pro-forma, Purchase Order*) có hình học giống hệt hóa đơn thật nên bộ lọc cấu trúc không thể phân biệt — hướng nâng cấp rõ ràng là thêm lớp từ khóa ngữ nghĩa chặn chứng từ B2B và mở rộng regex `TAX`/dấu cách."*
6. **Thầy hỏi:** *"Tập test 200 đơn có bị rò rỉ dữ liệu không?"*
   - **Đáp 20 giây:** *"`0/200` đơn trùng tập `dev` cũ và `dev_100` mới (đã kiểm tra cả mã ID lẫn mã hash ảnh). Kiểm toán tự động phát hiện `22/80` đơn SROIE (`84/701` món = `12%`) từng nằm trong bộ `test v1` hồi giữa kỳ, nên nhóm báo cáo song song cả **toàn tập `701` món** (`M5: 85.9%`) và **bản sạch `0%` phơi nhiễm `617` món** (`M5: 84.3%`) — kết luận hoàn toàn nhất quán."*

---

## 5. Checklist Chuẩn Bị Trước Giờ G (Nguyên & 3 Người Nói)
- [ ] **Reset `learned_rules.json` trước khi lên sân khấu** (gọi `POST /api/receipts/clear-learned` hoặc xóa file `results/categorizer/learned_rules.json`) để Hóa đơn #1 `X51005757346` chắc chắn hiện `Other` rồi mới dạy máy sang `05`!
- [ ] **Mở sẵn 2 tab sát nhau:** Tab 1 = Web App (`http://localhost:5173/receipts/new`), Tab 2 = Slide (4 slide gọn, đã nhúng `chart_5_models_comparison.png` và `chart_per_class_f1_9_coicop.png`).
- [ ] **Chạy nháp đúng 1 vòng bấm giờ 4:50** trước buổi thuyết trình để khớp nhịp chuyển tay giữa Phương Anh -> Hà -> Hân và thao tác click chuột của Nguyên.
