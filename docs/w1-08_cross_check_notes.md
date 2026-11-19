# W1-08 / W1-12: kiểm tra chéo nhãn và đồng bộ assign_Nguyen_80.csv

## Đã áp dụng cho assign_Nguyen_80.csv
- Quy tắc chung: dòng KHÔNG có tên sản phẩm (chỉ số lượng/đơn giá/mã) -> Other. Căn cứ: Thư gán Other cho ITEM_097, 151, 145; bản Backup cũng để "6.00 BOXS X 17.00" là Other; 5 dòng cùng loại của Nguyên vốn đã là Other.
- 23 dòng của Nguyên đổi từ 09/11 (suy từ loại cửa hàng) sang Other. Danh sách: changes_assign_Nguyen_80.csv.
- Giữ nguyên ITEM_129 "KATE AWAY" (suất mang đi -> 11), ITEM_066 "1 SET C" (combo ăn uống -> 11) và ITEM_075 "H/C A4" (giấy A4 -> 09) vì vẫn có mô tả hàng.

## Bất đồng nằm ở file của người khác (chưa sửa, cần họ/nhóm chốt)
| Dòng | Thư | Hân | Nguyên | Đề xuất |
|---|---|---|---|---|
| O.C JUMBO (7 dòng Thư, 3 dòng Hân, 3 dòng Nguyên) | Other | 01 | 01 | Thư sửa 7 dòng về 01 (bánh mì Gardenia; Thư đã gán O.C. WHITE là 01) |
| CAPPUCINO (Thư ITEM_049 / Hân ITEM_182) | 11 | 01 | - | Hân sửa ITEM_182 về 11 |
| CHP_BWL CK (Hân ITEM_122 / Nguyên ITEM_234) | - | 01 | 11 | Hân sửa về 11 (món ăn tại nhà hàng) |
| MILO (Hân ITEM_149 / Nguyên ITEM_009) | - | 01 | 11 | Hân sửa về 11 (cùng dạng "TEH (B)" Thư gán 11) |
| Pizza 9" (Hân ITEM_089 "9\"NYC (CP)" / Nguyên ITEM_168) | - | 01 | 11 | Hân sửa về 11 |

## Đã chốt (Thư – W1-08 / W2-08)
- `ITEM_060` (xà phòng Dove): đã chốt đổi từ `"12"` (COICOP 1999) sang `"13"` (COICOP 2018, chăm sóc cá nhân) và cập nhật trong cả `assign_Nguyen_80.csv` lẫn `items_240_master_labeled.csv`. Nhóm thống nhất chỉ dùng COICOP 2018.
- `O.C JUMBO` (7 dòng của Thư): Thư đã cập nhật đồng bộ về `"01"` (bánh mì Gardenia) trong `assign_Thu_80.csv`; `ITEM_127` (`BONZ SAVER`) chốt `"Other"` theo quy tắc 2 (không chắc chắn tên sản phẩm).
- **Về tỷ lệ `Other` trong benchmark 240 item:** Sau khi đồng bộ quy tắc 6 (dòng không có tên sản phẩm -> `Other`), file của Nguyên có 23 dòng chỉ có số lượng/đơn giá nên tỷ lệ `Other` nhãn thật của cả bộ 240 item khoảng 23%. Giải pháp đã chốt: giữ nguyên bộ 240 item đã khóa để không làm xáo trộn split `dev`/`test` của Hân, đồng thời trong `scripts/bench_categorizer.py` báo cáo song song 2 chỉ số:
  1. **`hang_hoa` (số chính):** lọc bỏ các dòng không phải hàng hóa / không có tên sản phẩm theo quy tắc 6 & 7.
  2. **`tat_ca`:** tính trên toàn bộ dòng để minh bạch tuyệt đối.
