# Kiểm toán độ phủ & rò rỉ: hand_labelled_test_200.csv (chỉ batch wildreceipt_120)

- Test: 120 hóa đơn, 481 món có nhãn. Dev: 120 hóa đơn, 358 món có nhãn.

## R1/R2 Phủ nhãn COICOP và độ tin cậy

| Nhóm | Món test | Món dev | ≥ sàn 10 | Nửa-khoảng tin cậy 95% nếu acc=90% |
|---|---|---|---|---|
| 01 | 123 | 103 | ✓ | ±5% |
| 02 | 44 | 4 | ✓ | ±9% |
| 03 | 32 | 0 | ✓ | ±11% |
| 05 | 17 | 83 | ✓ | ±15% |
| 06 | 9 | 7 | ✗ | ±20% |
| 07 | 10 | 10 | ✓ | ±19% |
| 09 | 16 | 22 | ✓ | ±15% |
| 11 | 178 | 82 | ✓ | ±4% |
| 13 | 22 | 12 | ✓ | ±13% |
| Other | 30 | 35 | | |

**R1: FAIL** (9/9 nhóm có ≥10 món: 8/9). **R2 cảnh báo:** nhóm 05, 06, 07, 09, 13 có <30 món, chỉ nên báo cáo gộp, không kết luận riêng từng nhóm.

## R3 Rò rỉ: hóa đơn SROIE trong test trùng với tập đã dùng

Test có 0 hóa đơn SROIE + 120 hóa đơn WildReceipt (WildReceipt không có tập dev tương ứng).

| Tập đối chiếu | Số đơn trùng / SROIE test | Ghi chú |
|---|---|---|
| hand_labelled_dev (120 đơn) | 0/0 |  |
| split dev cũ (240 đơn) | 0/0 |  |
| split test cũ (120 đơn) | 0/0 |  |
| master 240: đơn dev | 0/0 |  |
| master 240: đơn test (đã dùng chỉnh từ điển) | 0/0 |  |
| backup_candidates | 0/0 |  |

**R3: KHÔNG ĐO ĐƯỢC** (không có hóa đơn SROIE để đối chiếu). WildReceipt không có tập dev tương ứng nên được coi là ngoài miền; chưa kiểm tra trùng ảnh gốc WildReceipt với dữ liệu nguồn đã dùng.

**Mức phơi nhiễm:** 0/481 món test (0%) nằm trong 0 hóa đơn đã dùng chỉnh từ điển; 0 món (0.0%) có dòng đã xuất hiện trực tiếp trong benchmark test v1. Cách xử lý: báo cáo kèm bản loại trừ các hóa đơn này (cột `exposed` trong file chuyển đổi, cờ `--exclude-exposed`).

**Tên món trùng một món trong dev (so theo từ chữ cái):** WildReceipt: 0/481 (0%). Tỷ lệ cao nghĩa là test dễ vì dev đã thấy tên đó.

## R4 Đa dạng cửa hàng (xấp xỉ theo 2 từ đầu của dòng tên)

- Số khóa cửa hàng khác nhau: 110 / 120 hóa đơn. Top: WALMART (5), (không xác định) (4), MORE SAVING (2), SAFEWAY (2), PIZZA HUT (2), 10759 SAN (1)

**R4: PASS**: chuỗi lớn nhất chiếm 4.2% (trần 5%).

## R5 Đa miền dữ liệu

| Nguồn | Số món | Tỷ trọng | Nhóm có mặt |
|---|---|---|---|
| WildReceipt (Mỹ, ảnh chụp) | 481 | 100% | 01:123, 02:44, 03:32, 05:17, 06:9, 07:10, 09:16, 11:178, 13:22, Other:30 |

nhóm 02: 44 món từ WildReceipt / 0 từ SROIE; nhóm 03: 32 món từ WildReceipt / 0 từ SROIE; nhóm 13: 22 món từ WildReceipt / 0 từ SROIE. Nếu nhóm hiếm gần như chỉ đến từ một nguồn thì accuracy theo nhóm bị lẫn với hiệu ứng miền.

**R5: FAIL**

## R6 Đa bố cục

| Đặc trưng | Số lần |
|---|---|
| món tách dòng (note 'name on line') | 0 |
| món không in giá (no price printed / meal component) | 0 |
| dòng giảm giá (kind D) | 0 |
| dòng thuế (kind T) | 0 |
| dòng làm tròn (kind R) | 0 |
| dòng phí phục vụ (kind S) | 0 |
| món nhãn Other (không phải hàng hóa / không rõ) | 30 |

**R6: KHÔNG ĐO ĐƯỢC**: batch WildReceipt chỉ được gán nhãn tên món + COICOP, không có nhãn loại dòng (T/R/D/S) hay ghi chú bố cục, nên các số 0 ở trên là do thiếu nhãn chứ không chứng minh bố cục đơn điệu.

## Kết luận

| Quy tắc | Kết quả |
|---|---|
| R1 | FAIL |
| R4 | PASS |
| R5 | FAIL |
| R3, R6 | không đo được với batch này |
