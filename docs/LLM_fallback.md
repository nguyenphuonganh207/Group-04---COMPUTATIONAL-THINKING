# LLM fallback cho phân loại COICOP (Gemini API)

Hướng lai: **luật/từ điển trước, LLM chỉ xử lý item bị xếp vào Other**. Mặc định tắt.

## Vì sao dùng Gemini
- OpenAI API tính phí theo token và phải nạp tiền trước, không có gói miễn phí dùng lâu dài.
- Gemini API có **gói miễn phí** (Google AI Studio), đủ cho đồ án này. Gói miễn phí có giới hạn số lượt gọi mỗi phút/ngày (RPM/RPD) và có thể thay đổi theo thời điểm, xem tại https://aistudio.google.com/rate-limit. Vì vậy module có cache và tự thử lại khi gặp lỗi 429.

## Lấy khóa và bật
1. Vào https://aistudio.google.com/apikey, đăng nhập Google, bấm "Create API key".
2. PowerShell, trong thư mục gốc repo:
```powershell
$env:SMART_RECEIPT_LLM = "1"
$env:GEMINI_API_KEY = "<khóa của bạn>"          # không ghi khóa vào file trong repo
$env:SMART_RECEIPT_LLM_MODEL = "gemini-2.5-flash" # tùy chọn (đây cũng là mặc định)
python demo_thu.py
```
Biến `GOOGLE_API_KEY` cũng được chấp nhận thay cho `GEMINI_API_KEY`.

## Hành vi
- Item đã trúng luật: giữ nguyên, không gọi API.
- Item ra Other: gửi tên item (và tên cửa hàng nếu có) lên Gemini, nhận lại `{category, confidence}`.
- Giữ Other nếu: tắt, thiếu khóa, lỗi mạng, JSON sai, mã ngoài danh sách, LLM trả Other, hoặc điểm < `SMART_RECEIPT_LLM_MIN_CONF` (mặc định 0,6).
- Gặp lỗi 429 (hết lượt/phút) hoặc 503 (quá tải): chờ rồi thử lại tối đa 2 lần, vẫn lỗi thì giữ Other và không ghi cache.
- Dòng không có chữ (chỉ mã/số) hoặc dòng giảm giá, thuế, tổng không gọi API.
- `confidence` của LLM bị chặn trần 0,8 (luật cho 0,9). Chỉ là điểm heuristic, không phải xác suất.
- Cache: `results/categorizer/llm_cache.json`. Lần chạy lại giống nhau và không tốn lượt gọi thêm.
- Item được LLM gán không còn là Other, nên `needs_review` không đánh dấu nữa. Phân biệt bằng confidence ≤ 0,8.

## Quy trình đánh giá (quan trọng)
1. Chỉ đo và chỉnh (prompt, `MIN_CONF`) trên **dev**: `python scripts/bench_categorizer.py dev` với biến môi trường đã bật.
2. Held-out: dùng bộ `test_v2` theo `docs/Quy_trinh_held_out_moi.md`, chạy `freeze` rồi `test_v2` đúng một lần.
3. Ghi rõ trong báo cáo: kết quả luật thuần và kết quả hybrid, tỷ lệ Other của từng loại, số item gọi API.

## Quyền riêng tư
- Chỉ gửi tên item và tên cửa hàng, không gửi giá hay ảnh hóa đơn.
- Ở gói miễn phí, Google có thể dùng dữ liệu gửi lên để cải thiện sản phẩm. Vì vậy không gửi thông tin cá nhân thật của người dùng.
