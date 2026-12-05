# Quy tắc phân loại COICOP và định nghĩa nhãn (Bản cuối)

**Smart Receipt – Group 04 | W1-07, W1-08, W2-08 | Người làm: Thư**
Bản quy tắc và định nghĩa nhãn đã thống nhất giữa Thư, Hân và Nguyên sau kiểm tra chéo.

## 1. Vị trí của mô-đun trong pipeline

| Bước | Người làm | Thư nhận / trả gì |
| --- | --- | --- |
| Nạp và chuẩn hóa OCR (W1-01) | Phương Anh | Không dùng trực tiếp |
| Dựng dòng, tách HEADER/BODY/FOOTER (W1-03) | Khôi | Không dùng trực tiếp |
| Tách item (W1-05) | Hà | **Đầu vào của Thư:** `items[].name` |
| Phân loại COICOP (W1-07) | **Thư** | **Đầu ra:** `items[].category`, `items[].confidence` |

- `category` là chuỗi: mã COICOP ("01", "06", ...) hoặc `"Other"`.
- Pipeline gọi `src.categorizer.categorizer.categorize(item_name)` và nhận `(category, confidence)` (theo chữ ký trong `stubs.py` của Phương Anh). Pipeline tự đặt trạng thái cần xem lại, nên mô-đun không thêm trường `needs_review` vào item.
- `confidence` là số từ 0.0 đến 1.0. Đây là điểm heuristic để so với ngưỡng, **không phải xác suất**.
- Nếu `guardrail.is_receipt` là False (status `REJECTED`) thì mô-đun bỏ qua, giữ `items` rỗng (đúng mục 5 của schema).

## 2. Các nhóm COICOP Level 1 được dùng

| Mã | Tên | Dùng cho | Ví dụ | Dễ nhầm |
| --- | --- | --- | --- | --- |
| 01 | Food and non-alcoholic beverages | Thực phẩm, nước uống không cồn mua về | MILK, BREAD, COLA, MINERAL WATER | Món ăn chế biến sẵn tại quán hoặc mang về thì xếp 11 |
| 02 | Alcoholic beverages, tobacco | Rượu bia, thuốc lá | BEER, CIGARETTE | |
| 03 | Clothing and footwear | Quần áo, giày dép | SOCKS, T-SHIRT | |
| 05 | Household | Đồ gia dụng, vật tư vệ sinh nhà cửa | DETERGENT, LIGHT BULB, PLASTIC BAG | TISSUE (xem 13) |
| 06 | Health | Thuốc, vật tư y tế | PANADOL, VITAMIN C | MASK (y tế hay thường) |
| 07 | Transport | Xăng dầu, gửi xe | RON95, PARKING | |
| 09 | Recreation and culture | Đồ chơi, sách, văn phòng phẩm | MODELLING CLAY, NOTEBOOK, PEN | Văn phòng phẩm xếp 09 |
| 11 | Restaurants | Món ăn uống tại quán | NASI LEMAK, BURGER SET | Món chế biến sẵn mang về (T.AWAY, TA, B) vẫn là 11 theo COICOP 2018 mục 11.1.1.2; thực phẩm đóng gói mua ở cửa hàng mới là 01 |
| 13 | Personal care and misc. | Đồ chăm sóc cá nhân | SHAMPOO, TOOTHPASTE, SOAP | TISSUE, WIPES |
| Other | Không nhận ra | Item điểm thấp hơn ngưỡng, để người dùng tự gán | MYSTERY ITEM XYZ | |

**Đã chốt:** nhóm dùng COICOP 2018 (theo mục 4.4D của proposal): 08 là Information and communication, 13 là Personal care. Không cần đổi mã trong `COICOP_NAMES` và `KEYWORDS`.

## 3. Cách mô-đun gán category

1. **Chuẩn hóa tên:** viết hoa; thay ký tự đặc biệt bằng khoảng trắng; bỏ mọi từ bắt đầu bằng chữ số (mã vạch, `500ML`, `10S`, số lượng); bỏ đơn vị đứng riêng (KG, ML, PC...).
   Ví dụ: `9556939040116 KF MODELLING CLAY KIDDY FISH` → `KF MODELLING CLAY KIDDY FISH`.
2. **Tra từ điển** từ khóa → mã COICOP:
   - Trùng nguyên từ: `0.9`.
   - Từ bắt đầu bằng keyword (keyword dài từ 4 ký tự), ví dụ `BISCUITS`: `0.75`.
   - Từ ghép chứa keyword (keyword dài từ 4 ký tự, từ dài từ 6 ký tự): `0.65`.
   - Nhóm có nhiều keyword trúng: cộng `0.05` cho mỗi keyword thêm (tối đa `1.0`).
   - Dấu hiệu món tại quán / mang về (`(B)`, `(TA)`, `(I)`, `TAKE AWAY`, `T.AWAY`, `HALF BL`, khẩu phần `RICE S`/`MEAT S`): ưu tiên nhóm `11` (`0.9`), trừ rượu bia/thuốc lá (luôn `02`) và snack đóng gói.
3. **Chọn nhóm điểm cao nhất.** Nếu nhóm thứ hai chênh dưới `0.1` thì trừ `0.2` vào `confidence` (vì không chắc).
4. **So với `THRESHOLD`** (đã chốt `0.6` trên tập `dev` ở W2-08; tuần 1 khởi tạo `0.5`): từ ngưỡng trở lên thì gán category, thấp hơn thì `"Other"`.
5. Item không trúng keyword nào: `Other`, `confidence = 0.0`.

`THRESHOLD = 0.6` và trọng số điểm được chọn trên dữ liệu `dev`, không chỉnh trên tập `test`.

## 4. Các trường hợp khó (đã gặp trong dữ liệu mẫu)

- **`KF MODELLING CLAY KIDDY FISH`** (receipt_1): có chữ FISH (nhóm 01) nhưng là đất nặn, đúng nhãn là **09**. Mô-đun xếp 09 vì trúng hai keyword (MODELLING, CLAY), confidence bị trừ vì nhóm 01 sát điểm. Đây là ca tốt để cả nhóm thống nhất: *nhãn theo bản chất sản phẩm, không theo từ đơn lẻ trong tên*.
- Mã vạch ở đầu dòng (cột CODE/DESC) phải bỏ trước khi tra từ điển.
- Trên receipt_1, tên item và dòng số lượng/giá nằm ở hai dòng khác nhau (`1 PC * 9.000 0.00 9.00`). Hà cần ghép đúng để `name` không dính phần giá; Thư chỉ nhận `name` đã sạch.

## 5. Định nghĩa nhãn cho benchmark (W1-08), bản cập nhật sau khi gán nhãn

Nguyên tắc chung cho cả 3 người gán nhãn:

1. Gán theo **bản chất sản phẩm** (đây là sản phẩm gì, dùng để làm gì), không theo thương hiệu hay một từ đơn lẻ.
2. Chỉ dùng các nhóm ở mục 2. Không chắc thì ghi `Other` và ghi căn cứ.
3. Item khó phải ghi **căn cứ** một dòng (ví dụ: "đất nặn trẻ em → đồ chơi → 09").
4. Món ăn/đồ uống chế biến sẵn bán tại quán → 11, kể cả khi mua mang về (T.AWAY, TA, B) và phí hộp mang về. Thực phẩm, đồ uống đóng gói mua ở cửa hàng/siêu thị → 01.
5. Văn phòng phẩm → 09. Đồ chăm sóc cá nhân dùng một lần (tissue, khăn ướt) → 13, trừ khi nhóm thống nhất khác.
6. Dòng không có tên hàng (chỉ có số lượng/giá hoặc mã vạch) → `Other`. Không gán theo loại cửa hàng.
7. Dòng không phải hàng hóa (thanh toán, làm tròn, giảm giá, tổng) → `Other`, căn cứ ghi rõ "Dòng không phải hàng hóa" để lọc khi tính tỉ lệ Other.
8. Bia, rượu đều là 02 kể cả khi ghi ở nhà hàng (theo cách Hân và Nguyên đang gán).
9. Mã 13 là Personal care (COICOP 2018). Mã 12 là bảo hiểm và tài chính, không dùng cho hàng hóa.

Các điểm **đã chốt sau thảo luận nhóm (W1-08 / W2-08)**:

- **Bánh bán lát/bánh ngọt:** Theo ngữ cảnh hóa đơn/cửa hàng: tiệm bánh đóng gói mang về (cùng receipt với bánh mì ổ, `BUN`, `WHOLEMEAL`, `O.C`) → `01`; quán cà phê hoặc nhà hàng (cùng receipt với đồ uống pha tại quán như `LATTE`, `CHAM`) → `11`.
- **Đồ uống có dấu `(B)`, `(TA)`, `(I)` như `MILO (B)`, `TEH (B)`:** Chốt `11` theo quy tắc 4 (đồ uống pha tại quán đóng bịch/ly mang về).
- **Combo ăn nhanh / món chế biến tại nhà hàng (`NUGGETS` tại quán, `9"NYC` pizza Domino's):** Chốt `11` theo quy tắc 4 (`NUGGETS` đóng gói mua ở siêu thị mới là `01`).
- **`TISSUE`, `WIPES`:** Chốt `13` (chăm sóc cá nhân dùng một lần).
- **`MASK`:** Chốt `06` (vật tư y tế/sức khỏe trong ngữ cảnh nhà thuốc).
- **Túi đựng (`BAG`, `PLASTIC BAG`):** Trong file tổng hợp `items_240_master_labeled.csv` thống nhất gán `05`; riêng dòng thiếu tên sản phẩm cụ thể (`15*BAG`) trong `assign_Thu_80.csv` được ghi nhận ở nhóm `Other` theo quy tắc 6.
- **Nạp thẻ giao thông Touch 'n Go (`TNG RELOAD`):** Trong file tổng hợp `items_240_master_labeled.csv` gán `07` (chi phí giao thông); dịch vụ cắt chìa khóa trong benchmark của Thư để `Other` (không phải hàng hóa).

## 6. Việc W1-08 còn chờ và kết quả kiểm tra chéo

- Nhãn của Thư: đã gán 80 item trong `data/benchmark/assign_Thu_80.csv`, 14 dòng ghi "[Chưa chắc]".
- **Kiểm tra chéo nhãn của Hân:** Thư gán độc lập (không xem nhãn Hân) 30 item lấy ngẫu nhiên (seed 42) từ `assign_Han_80.csv`. Khớp 26/30 (87%). 4 dòng lệch:
  - `ITEM_044` (`MS SWM ENZO RT`, AEON): Hân gán 01, Thư gán 03 (có thể là đồ bơi). Cần xem receipt X51007846305 để chắc.
  - `ITEM_089` (`9"NYC (CP)`, pizza Domino's): Hân gán 01, Thư gán 11. Nguyên cũng gán dòng cùng dạng (ITEM_168 bản cũ) là 11.
  - `ITEM_236` (`GREEN APPLE JUICE (S)`, quán Banh Mi Cafe): Hân gán 01 vì "mua về", Thư gán 11 vì là đồ uống ở quán. Nguyên gán `TRA DA` cùng quán là 11.
  - `ITEM_209` (`HYGIENIC 7.5 INCH COLO`): Hân gán 05, Thư gán `Other` vì không rõ là hàng gì.
  - Xu hướng chung: Hân hay gán đồ uống/món ăn ở quán là 01 với căn cứ "mua về". Cần thống nhất theo quy tắc 4.
- **Kiểm tra chéo nhãn của Nguyên:** Nguyên đã gán lại trên danh sách mới (`assign_Nguyen_80.csv`, 80/80 dòng khớp). Thư gán độc lập 30 item lấy ngẫu nhiên (seed 42), khớp 28/30 (93%). 2 dòng lệch, cả hai do Thư không biết tên cửa hàng:
  - `ITEM_087` (`IMPORTED VEGGIES`): Nguyên gán 11 vì receipt của quán cơm UNIHAKKA, Thư gán 01.
  - `ITEM_237` (`BERRY EASY`): Nguyên gán 11 vì mua tại quán TIMELESS KITCHENETTE, Thư gán Other.
  - Bài học: loại cửa hàng quyết định nhãn 11 hay 01 cho các tên viết tắt; Thư nên tra cửa hàng trước khi gán những dòng khó.
- **Nhãn của Thư sau khi đối chiếu cùng receipt:** `ITEM_121` (BLACKFOREST CHZ) đổi 01 thành 11 vì cùng receipt với `ICED CAFE LATTE` (quán cà phê); `ITEM_166` (VEGGIES) đổi 01 thành 11 vì cùng receipt với `1 MEAT + 3 VEGE` (quán cơm).
- **Lệch giữa `assign_Thu_80.csv` và `items_240_master_labeled.csv` (file gộp của Nguyên, 13 dòng, cần họp chốt):**
  - `O.C JUMBO` (7 dòng): file gộp là Other, Thư giữ 01 vì Hân và Nguyên đều gán `O.C JUMBO` là 01.
  - `ITEM_127` `BONZ SAVER`: file gộp Other; Thư giữ 01 vì cùng receipt với `O.C. WHITE` (bánh mì).
  - `ITEM_139` `1X SALTED`: file gộp Other; Thư giữ 11 vì cùng receipt với `1X THAI` (quán lẩu nướng, Nguyên gán 11).
  - `ITEM_007` (`15*BAG`): file gộp 05; Thư giữ Other (không có tên hàng).
  - `ITEM_064` (máy in séc): file gộp 09; Thư giữ Other.
  - `ITEM_118` (TNG RELOAD): file gộp 07; Thư giữ Other (nạp tiền vào thẻ, không phải hàng hóa).
  - `ITEM_163` (cắt chìa khóa): file gộp 05; Thư giữ Other (là dịch vụ).
- Nhãn `ITEM_060` (Dove) của Nguyên trong bản cũ là 12, phải là 13.
