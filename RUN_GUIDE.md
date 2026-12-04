# RUN_GUIDE – Smart Receipt

Hướng dẫn chạy pipeline từ file `.txt` OCR (SROIE) đến bản ghi JSON cuối.
Group 04 – Ngũ Long Công Chúa. Người soạn: Phương Anh.

> Tài liệu đã chốt đầy đủ thông số từ mã nguồn chính thức của cả 6 thành viên.

---

## 1. Chuẩn bị môi trường

| Yêu cầu | Chi tiết |
|---|---|
| Python | 3.11 trở lên (`semantic_splitter` dùng `enum.StrEnum`; đã thử trên 3.12 / 3.14) |
| Thư viện chạy pipeline lõi | Không cần cài thêm (tất cả 7 bước offline & gọi Gemini REST API đều dùng thư viện chuẩn Python) |
| Thư viện chạy test | `pytest` |
| Thư viện tùy chọn của các mô-đun khác | • **Chế độ Hybrid LLM (Hà, Thư):** đặt biến môi trường `GEMINI_API_KEY` (model mặc định `gemini-3.5-flash-lite`, dùng `urllib` chuẩn).<br>• **So sánh 5 model & vẽ biểu đồ (Thư):** `scikit-learn`, `matplotlib`.<br>• **Web App (`backend/` & `frontend/`):** `fastapi`, `uvicorn[standard]`, `pyjwt`, `python-multipart` (`backend/requirements.txt`) và `Node.js` (`frontend/`). |

Cài thư viện:

```powershell
python -m pip install pytest
```

Nếu gõ `pip` báo không tìm thấy lệnh, luôn dùng dạng `python -m pip ...` (Windows có thể dùng `py -m pip ...`).

Kiểm tra Python:

```powershell
python --version
```

## 2. Cấu trúc thư mục

```
<thư mục gốc project>/
├─ src/
│  ├─ __main__.py            ← điểm vào của lệnh `python -m src`
│  ├─ loader/loader.py       ← đọc file OCR (W1-01)
│  ├─ normalizer/normalizer.py ← chuẩn hóa chữ và số (W1-01)
│  ├─ schema/schema.py       ← schema, bản ghi mẫu, validate_record (W1-02)
│  ├─ schema/stubs.py        ← bản giả khi mô-đun thật chưa có
│  ├─ pipeline/pipeline.py   ← khung pipeline + CLI (W1-02, W2-01)
│  ├─ semantic_splitter/ ... ← Khôi
│  ├─ guardrail/ ...         ← Nguyên
│  ├─ header_footer/ ...     ← Khôi
│  ├─ item_parser/ ...       ← Hà
│  ├─ categorizer/ ...       ← Thư
│  └─ arithmetic ...         ← Hà
├─ data/                     ← file .txt đầu vào
├─ tests/
└─ measure_normalizer.py     ← script đo normalizer
```

Mỗi thư mục trong `src/` phải có file `__init__.py` (để trống cũng được).

## 3. Đầu vào cần chuẩn bị

* File `.txt` OCR của SROIE, **một file = một hóa đơn**, mã hóa UTF-8.
* Mỗi dòng có dạng: `x1,y1,x2,y2,x3,y3,x4,y4,<chữ>` (8 số tọa độ rồi đến chữ; chữ có thể chứa dấu phẩy).
* Tên file (bỏ `.txt`) chính là `receipt_id`, ví dụ `X51005442361.txt` → `"X51005442361"`.
* Dòng sai định dạng (thiếu số, tọa độ không phải số, chữ rỗng) sẽ bị **bỏ qua kèm cảnh báo**, chương trình không dừng.

Đặt các file vào thư mục `data/` (hoặc thư mục bất kỳ, chỉ cần truyền đường dẫn khi chạy).

## 4. Lệnh chạy

**Luôn chạy từ thư mục gốc project** (thư mục chứa `src/`), ví dụ:
`D:\Projects\Group-04---COMPUTATIONAL-THINKING`.

```powershell
# Một file, in JSON ra màn hình
python -m src data/sample_receipt.txt

# Một file, ghi ra file JSON
python -m src data/sample_receipt.txt -o ket_qua.json

# Cả thư mục, mỗi hóa đơn ra một file <receipt_id>.json trong output/
python -m src data/ -o output/

# Chế độ nghiêm ngặt: không dùng bản giả (dùng khi kiểm tra bản MVP cuối)
python -m src data/ -o output/ --strict

# In log chi tiết để tìm lỗi
python -m src data/sample_receipt.txt -v
```

Chạy test:

```powershell
python -m pytest -q
```

Đo normalizer (W2-02):

```powershell
python measure_normalizer.py data/dev/ --out normalizer_report.json
```

## 5. Tham số có thể chỉnh

### Tham số dòng lệnh

| Tham số | Ý nghĩa | Mặc định |
|---|---|---|
| `input` | File `.txt` hoặc thư mục chứa các file `.txt` | bắt buộc |
| `-o`, `--output` | File `.json` (nếu input là file) hoặc thư mục (nếu input là thư mục) | in ra màn hình / `output/` |
| `--strict` | Không dùng bản giả: thiếu mô-đun thật hoặc mô-đun lỗi thì dừng | tắt |
| `-v`, `--verbose` | In log chi tiết | tắt |

### Tham số trong code của từng mô-đun

| Tham số | Nơi chỉnh | Người phụ trách | Giá trị đã chốt |
|---|---|---|---|
| Tolerance số học (từ dòng làm tròn) | `src/item_parser/checker.py` (`BASE_TOLERANCE`, `MAX_ROUNDING_TOLERANCE`, `check_totals`) | Hà | `BASE_TOLERANCE = 0`, `MAX_ROUNDING_TOLERANCE = 10` xu (`max(min(abs(rounding), 10), 0)`) |
| Threshold category (dưới ngưỡng → `Other`) | `src/categorizer/categorizer.py` (`THRESHOLD`, `HYBRID_RULE_MIN_CONF`, `LEARNED_CONFIDENCE`) | Thư | Offline `THRESHOLD = 0.6`; Hybrid LLM `HYBRID_RULE_MIN_CONF = 0.8`; Tự học `0.85` / OOV `0.70` (`learned_rules.json`) |
| Trọng số điểm guardrail, ngưỡng chấp nhận (mặc định ≥ 5) | `src/guardrail/checker.py` (`W_TOTAL`, `W_DATE`, `W_ALIGN_MAX`, `W_TAX`, `REQUIRE_TOTAL`, `check_receipt`) | Nguyên | `W_TOTAL = 3`, `W_DATE = 1`, `W_ALIGN_MAX = 3`, `W_TAX = 1` (tổng 8); `min_score = 5`, `right_margin_tol = 25`, `REQUIRE_TOTAL = True` |
| Đường dẫn module/hàm của từng bước | bảng `STAGES` trong `src/pipeline/pipeline.py` | Phương Anh | xem mục 6 |

> Khóa tham số trước khi chạy held-out; không đổi sau khi đã biết kết quả test.

## 6. Cách pipeline nối mô-đun

Thứ tự gọi: `load → splitter → guardrail → header_footer → item_parser → categorizer → arithmetic → bản ghi cuối`.

| Bước | Module (trong `STAGES`) | Hàm | Người phụ trách |
|---|---|---|---|
| splitter | `src.semantic_splitter.semantic_routing` | `build_lines` | Khôi |
| guardrail | `src.guardrail.checker` | `check_receipt` | Nguyên |
| header_footer | `src.header_footer.extractor` | `extract_header_footer` | Khôi |
| item_parser | `src.item_parser.parser` | `parse_items` | Hà |
| categorizer | `src.categorizer.categorizer` | `categorize` | Thư |
| arithmetic | `src.arithmetic` (gọi `src.item_parser.checker.check_totals`) | `check_arithmetic` | Hà |

Nếu một module chưa có hoặc sai đường dẫn, pipeline **dùng bản giả** (dữ liệu mẫu) và in dòng cảnh báo cuối lệnh. Với `--strict` thì dừng và báo lỗi.

## 7. Kết quả

### Mẫu output (một hóa đơn được chấp nhận)

> Mẫu dưới đây lấy từ bản ghi mẫu của schema; giá trị thật phụ thuộc vào các mô-đun.

```json
{
  "receipt_id": "sample_receipt",
  "guardrail": { "is_receipt": true, "score": 7, "reasons": [] },
  "store": "F&P PHARMACY",
  "date": "03/04/18",
  "date_ambiguous": true,
  "items": [
    {
      "name": "PANADOL ACTIFAST 10S",
      "quantity": 2,
      "unit_price": 1250,
      "line_total": 2500,
      "category": "06",
      "confidence": 0.92
    }
  ],
  "totals": {
    "subtotal": 3260,
    "tax": 0,
    "discount": 0,
    "rounding": 0,
    "extracted_total": 3260,
    "total_candidates": [3260],
    "calculated_total": 3260
  },
  "validation": {
    "status": "OK",
    "warnings": ["Date 03/04/18 is ambiguous (DD/MM/YY vs MM/DD/YY)"]
  }
}
```

### Mẫu output (hóa đơn bị từ chối)

```json
{
  "receipt_id": "menu_01",
  "guardrail": { "is_receipt": false, "score": 2, "reasons": ["No item lines found"] },
  "store": null,
  "date": null,
  "date_ambiguous": false,
  "items": [],
  "totals": {
    "subtotal": null, "tax": 0, "discount": 0, "rounding": 0,
    "extracted_total": null, "total_candidates": [], "calculated_total": 0
  },
  "validation": { "status": "REJECTED", "warnings": [] }
}
```

### Cách đọc kết quả

| Trường | Ý nghĩa |
|---|---|
| `validation.status = "OK"` | Tổng các item khớp tổng in trên hóa đơn (trong dung sai) |
| `validation.status = "NEEDS_REVIEW"` | Lệch số học, cần người xem lại |
| `validation.status = "REJECTED"` | Guardrail kết luận không phải hóa đơn; lý do ở `guardrail.reasons` |
| `validation.warnings` | Cảnh báo không gây dừng: dòng OCR bị bỏ qua, ngày mơ hồ, mô-đun lỗi... |
| Tiền (`unit_price`, `line_total`, `totals.*`) | Số nguyên theo đơn vị nhỏ nhất: `2.60` lưu thành `260` |
| Giá trị không xác định | `null` (không dùng `""` hay `0`) |

### Thông báo và mã thoát

| Thông báo | Ý nghĩa |
|---|---|
| `(!) Đang dùng bản ghi mẫu cho: ...` | Các bước đó vẫn chạy bằng bản giả → kết quả `store/date/items/totals` chưa phải kết quả thật |
| `Đã xử lý N file -> output/  {'OK': 2}` | Tóm tắt khi chạy cả thư mục, đếm theo `status` |
| `Không tìm thấy: ...` | Sai đường dẫn đầu vào (mã thoát 1) |
| `--strict: thiếu mô-đun thật (...)` | Một mô-đun chưa nối hoặc sai đường dẫn (mã thoát 1) |

Mã thoát: `0` = thành công; `1` = lỗi đầu vào, thiếu mô-đun ở chế độ `--strict`, hoặc có file xử lý lỗi khi chạy cả thư mục.

## 8. Lỗi thường gặp

| Lỗi | Nguyên nhân | Cách xử lý |
|---|---|---|
| `No module named src.__main__; 'src' is a package and cannot be directly executed` | Thiếu file `src/__main__.py` | Tạo file với 2 dòng: `from .pipeline.pipeline import main` và `raise SystemExit(main())` |
| `ModuleNotFoundError: No module named 'src'` | Đang đứng sai thư mục | `cd` về thư mục gốc project (nơi có `src/`) |
| `ImportError: attempted relative import...` | Chạy thẳng file `.py` | Dùng `python -m src ...` thay vì `python src/pipeline/pipeline.py` |
| `pip` không nhận ra lệnh | Chưa có `pip` trong PATH | Dùng `python -m pip ...`, hoặc cài lại Python và tích "Add python.exe to PATH" |
| Luôn ra `F&P PHARMACY` dù file khác | Các bước vẫn dùng bản giả | Xem dòng `(!) Đang dùng bản ghi mẫu...`, sửa đường dẫn trong `STAGES` |
| `Line N skipped: ...` trong `warnings` | Dòng OCR sai định dạng | Bình thường; kiểm tra dòng N của file gốc nếu cần |
| `Stage X failed (...)` trong `warnings` | Mô-đun X ném lỗi | Báo người phụ trách; chạy `-v` để xem chi tiết |

## 9. Checklist cho người chạy thử

Nhờ một bạn khác làm theo hướng dẫn trên một máy/thư mục sạch và ghi lại:

- [ ] Cài môi trường xong mà không cần hỏi thêm
- [ ] `python -m pytest -q` báo toàn bộ test qua
- [ ] `python -m src data/ -o output/ --strict` chạy hết, không báo `(!) Đang dùng bản ghi mẫu`
- [ ] Có file `.json` trong `output/` cho từng hóa đơn
- [ ] Hóa đơn bị từ chối có `status = "REJECTED"` và có lý do
- [ ] Chỗ nào khó hiểu: ghi lại để sửa hướng dẫn

Người chạy thử: ______________  Ngày: ______________  Ghi chú: ______________
