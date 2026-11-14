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

## Cần Thư chốt
- ITEM_060 (xà phòng Dove): đã đổi từ "12" (COICOP 1999) sang "13" (COICOP 2018, chăm sóc cá nhân). Nhóm thống nhất chỉ dùng COICOP 2018.
- Tỷ lệ Other: sau khi đồng bộ, Nguyên 42,5%; toàn bộ 240 item khoảng 23%, vượt mục tiêu <15%. Có thể thay các dòng không tên bằng item có tên lấy từ sheet Backup_80_Items (cần Hân giữ đúng tỷ lệ dev/test).
