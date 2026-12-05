# Quy trình held-out mới (test_v2) cho phân loại COICOP

## Vì sao cần
Test v1 (80 item split test trong `assign_Thu_80.csv`) đã bị dùng để chỉnh: test chạy một lần ngày 15/11 (THRESHOLD 0,5, accuracy 11/25, Other 60%), sau đó từ điển và ngưỡng được chỉnh lại ngày 19/11 với nhiều từ khóa trùng đúng các dòng lỗi test. Vì vậy test v1 **không còn là held-out**. Dev hiện tại cũng đã bị chỉnh nên số dev chỉ là số trên dữ liệu đã học.

## Bộ test mới
- File cần gán nhãn: `data/benchmark/test_v2_to_label.csv` (94 item từ 53 hóa đơn thuộc split test).
- Tạo bằng `scripts/make_fresh_test.py` (seed 42). Script không chạy categorizer và không gán nhãn.
- Chống rò rỉ:
  - Chỉ lấy hóa đơn trong split test.
  - Loại 42 hóa đơn đã có item trong benchmark 240 hoặc `backup_candidates.csv`.
  - Loại tên item đã xuất hiện trong benchmark 240 (so theo từ chữ cái, bỏ mã số). Kiểm tra: 0 tên trùng.
  - Mỗi hóa đơn tối đa 3 item, không lặp tên.
  - Tên item là tên do parser của Hà tách ra, đúng thứ pipeline đưa cho categorizer.

## Các bước (đúng thứ tự)
1. **Gán nhãn độc lập.** Hân hoặc Nguyên gán (không phải Thư, vì Thư viết từ điển). Điền cột `coicop_label`, `rationale`, `annotator`.
   - Theo `docs/Quy_tac_COICOP_va_dinh_nghia_nhan.md`.
   - Dùng cột `store_hint` để quyết định 11 hay 01.
   - Dòng không phải hàng hóa: nhãn `Other`, `rationale` ghi đúng "Dòng không phải hàng hóa".
   - Không xem dự đoán của categorizer khi gán.
   - Gán đủ tất cả dòng, không để trống. Cần ít nhất 80 dòng hàng hóa.
2. Lưu thành `data/benchmark/test_v2_labeled.csv` (cùng cột).
3. **Chỉnh trên dev nếu cần** (từ điển, THRESHOLD, prompt LLM). Không mở `test_v2_*` khi chỉnh.
4. `python scripts/bench_categorizer.py freeze` khóa mã băm của `categorizer.py`, dev và nhãn test_v2.
   - Script từ chối nếu nhãn test_v2 chưa đủ.
5. `python scripts/bench_categorizer.py test_v2` chạy đúng một lần. Kết quả ghi vào `results/categorizer/test_v2_result.json` và `test_v2_log.json`.
   - Script từ chối nếu `categorizer.py`, dev hoặc nhãn test_v2 đã đổi sau khi khóa, hoặc nếu đã chạy rồi.
6. Báo cáo con số đó dù tốt hay xấu. Không chỉnh tiếp bằng lỗi của test_v2.

## Nếu muốn so luật thuần với hybrid (LLM)
Cả hai phải được đo trên cùng một bộ test_v2, **trước khi freeze** chỉ chọn một cấu hình duy nhất. Không chạy test_v2 hai lần để chọn cấu hình tốt hơn.

## Ghi trong báo cáo và slide
- Test v1 bị rò rỉ: nêu số cũ (11/25, Other 60%) như kết quả tham khảo, và nói rõ đã chỉnh sau đó.
- Số held-out chính thức là số của test_v2.
- Mục tiêu Other dưới 15%: nếu chưa đạt thì ghi nhận rõ.

## Giới hạn đã biết
- Test_v2 cũng chỉ có khoảng 90 item, nên khoảng tin cậy rộng.
- Item nằm trong hóa đơn bị guardrail từ chối nhầm vẫn được lấy (vì lấy trực tiếp từ splitter và parser), nên số đo categorizer không bị ảnh hưởng bởi lỗi guardrail.
