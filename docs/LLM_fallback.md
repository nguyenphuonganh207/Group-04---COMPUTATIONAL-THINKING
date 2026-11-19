# LLM fallback cho phân loại COICOP

Hướng lai: **luật/từ điển trước, LLM chỉ xử lý item bị xếp vào Other**. Mặc định tắt.

## Bật
PowerShell, trong thư mục gốc repo:
```powershell
$env:SMART_RECEIPT_LLM = "1"
$env:OPENAI_API_KEY = "<khóa của bạn>"      # không ghi khóa vào file trong repo
$env:SMART_RECEIPT_LLM_MODEL = "gpt-4o-mini" # tùy chọn
python demo_thu.py
```

## Hành vi
- Item đã trúng luật: giữ nguyên, không gọi API.
- Item ra Other: gửi tên item (và tên cửa hàng nếu có) lên OpenAI, nhận lại `{category, confidence}`.
- Giữ Other nếu: tắt, thiếu khóa, lỗi mạng, JSON sai, mã ngoài danh sách, LLM trả Other, hoặc điểm < `SMART_RECEIPT_LLM_MIN_CONF` (mặc định 0,6).
- Dòng không có chữ (chỉ mã/số) không gọi API (quy tắc 6).
- `confidence` của LLM bị chặn trần 0,8 (luật cho 0,9). Chỉ là điểm heuristic, không phải xác suất.
- Cache: `results/categorizer/llm_cache.json`. Lần chạy lại giống nhau và không tốn phí thêm.
- Item được LLM gán không còn là Other, nên `needs_review` không đánh dấu nữa. Phân biệt bằng confidence ≤ 0,8.

## Quy trình đánh giá (quan trọng)
1. Chỉ đo và chỉnh (prompt, `MIN_CONF`) trên **dev**: `python scripts/bench_categorizer.py dev` với biến môi trường đã bật.
2. Test cũ đã bị dùng để chỉnh từ điển nên không còn là held-out. Cần lấy bộ test mới (ví dụ từ `data/benchmark/backup_candidates.csv`), gán nhãn trước, rồi chạy `freeze` và `test` đúng một lần.
3. Ghi rõ trong báo cáo: kết quả luật thuần và kết quả hybrid, tỷ lệ Other của từng loại, số item gọi API.

## Quyền riêng tư và chi phí
- Chỉ gửi tên item và tên cửa hàng, không gửi giá hay ảnh hóa đơn.
- Chi phí xấp xỉ số item Other duy nhất (nhờ cache).
