# Kiểm toán độ phủ & rò rỉ: hand_labelled_test_200.csv

- Test: 200 hóa đơn, 701 món có nhãn. Dev: 120 hóa đơn, 358 món có nhãn.

## R1/R2 Phủ nhãn COICOP và độ tin cậy

| Nhóm | Món test | Món dev | ≥ sàn 10 | Nửa-khoảng tin cậy 95% nếu acc=90% |
|---|---|---|---|---|
| 01 | 162 | 103 | ✓ | ±5% |
| 02 | 48 | 4 | ✓ | ±9% |
| 03 | 35 | 0 | ✓ | ±10% |
| 05 | 71 | 83 | ✓ | ±7% |
| 06 | 14 | 7 | ✓ | ±16% |
| 07 | 11 | 10 | ✓ | ±18% |
| 09 | 34 | 22 | ✓ | ±10% |
| 11 | 267 | 82 | ✓ | ±4% |
| 13 | 22 | 12 | ✓ | ±13% |
| Other | 36 | 35 | | |

> Nhóm ngoài 9 nhóm đã chốt: 08 (1 món). Phải quyết định: thêm nhóm vào hệ thống hoặc loại khỏi chỉ số (hiện không mô hình nào có nhãn đó).

**R1: PASS** (9/9 nhóm có ≥10 món: 9/9). **R2 cảnh báo:** nhóm 06, 07, 13 có <30 món, chỉ nên báo cáo gộp, không kết luận riêng từng nhóm.

## R3 Rò rỉ: hóa đơn SROIE trong test trùng với tập đã dùng

Test có 80 hóa đơn SROIE + 120 hóa đơn WildReceipt (WildReceipt không có tập dev tương ứng).

| Tập đối chiếu | Số đơn trùng / SROIE test | Ghi chú |
|---|---|---|
| hand_labelled_dev (120 đơn) | 0/80 |  |
| split dev cũ (240 đơn) | 0/80 |  |
| split test cũ (120 đơn) | 80/80 |  |
| master 240: đơn dev | 0/80 |  |
| master 240: đơn test (đã dùng chỉnh từ điển) | 22/80 | **RÒ RỈ** |
| backup_candidates | 14/80 |  |

**R3: FAIL**: 22/80 hóa đơn SROIE của test đã nằm trong dev hoặc đã được dùng để chỉnh từ điển.

**Mức phơi nhiễm:** 84/701 món test (12%) nằm trong 22 hóa đơn đã dùng chỉnh từ điển; 32 món (4.6%) có dòng đã xuất hiện trực tiếp trong benchmark test v1. Cách xử lý: báo cáo kèm bản loại trừ các hóa đơn này (cột `exposed` trong file chuyển đổi, cờ `--exclude-exposed`).

**Tên món trùng một món trong dev (so theo từ chữ cái):** SROIE: 53/220 (24%); WildReceipt: 0/481 (0%). Tỷ lệ cao nghĩa là test dễ vì dev đã thấy tên đó.

## R4 Đa dạng cửa hàng (xấp xỉ theo 2 từ đầu của dòng tên)

- Số khóa cửa hàng khác nhau: 163 / 200 hóa đơn. Top: UNIHAKKA INTERNATIONAL (8), GARDENIA BAKERIES (5), WALMART (5), SYARIKAT PERNIAGAAN (4), 3RD FLR (4), (không xác định) (4)

**R4: PASS**: chuỗi lớn nhất chiếm 4.0% (trần 5%).

## R5 Đa miền dữ liệu

| Nguồn | Số món | Tỷ trọng | Nhóm có mặt |
|---|---|---|---|
| WildReceipt (Mỹ, ảnh chụp) | 481 | 69% | 01:123, 02:44, 03:32, 05:17, 06:9, 07:10, 09:16, 11:178, 13:22, Other:30 |
| SROIE (Malaysia) | 220 | 31% | 01:39, 02:4, 03:3, 05:54, 06:5, 07:1, 08:1, 09:18, 11:89, Other:6 |

nhóm 02: 44 món từ WildReceipt / 4 từ SROIE; nhóm 03: 32 món từ WildReceipt / 3 từ SROIE; nhóm 13: 22 món từ WildReceipt / 0 từ SROIE. Nếu nhóm hiếm gần như chỉ đến từ một nguồn thì accuracy theo nhóm bị lẫn với hiệu ứng miền.

**R5: PASS**

## R6 Đa bố cục

| Đặc trưng | Số lần |
|---|---|
| món tách dòng (note 'name on line') | 141 |
| món không in giá (no price printed / meal component) | 4 |
| dòng giảm giá (kind D) | 16 |
| dòng thuế (kind T) | 65 |
| dòng làm tròn (kind R) | 17 |
| dòng phí phục vụ (kind S) | 3 |
| món nhãn Other (không phải hàng hóa / không rõ) | 36 |

**R6: PASS**

## Kết luận

| Quy tắc | Kết quả |
|---|---|
| R1 | PASS |
| R4 | PASS |
| R5 | PASS |
| R3 | FAIL |
| R6 | PASS |
