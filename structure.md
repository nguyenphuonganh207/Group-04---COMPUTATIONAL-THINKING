# Cấu Trúc Thư Mục & Hợp Đồng Module (Khôi — W1-03 & W1-04)

Tài liệu này mô tả cấu trúc thư mục chuẩn hóa của dự án trên nhánh `khoi_splitter` và hợp đồng giao tiếp (Pipeline Contract) với nhánh `feature/phuonganh-loader-normalizer`.

---

## 1. Sơ Đồ Cây Thư Mục

```text
Group-04---COMPUTATIONAL-THINKING/
├── src/
│   ├── __init__.py
│   ├── semantic_splitter/              # [W1-03] Module 4: Layout Analyzer (Gom dòng & Chia vùng)
│   │   ├── __init__.py                 # Export API của semantic_splitter (bao gồm build_lines)
│   │   ├── models.py                   # Định nghĩa BoundingBox, Line
│   │   ├── parser.py                   # Đọc & parse file OCR .txt (4 hoặc 8 tọa độ)
│   │   ├── line_clustering.py          # Gom cụm các BoundingBox thành Line theo y_center & median height
│   │   ├── body_anchor.py              # Pha 1: Spatial Body Anchoring ([body_start_idx, footer_start_idx))
│   │   └── semantic_routing.py         # Pha 2: Semantic Re-routing & hàm hợp đồng build_lines(boxes)
│   └── header_footer/                  # [W1-04] Module 5: Field Extractor (Store, Date, Totals)
│       ├── __init__.py                 # Export API của header_footer (extract_header_footer)
│       └── extractor.py                # Trích xuất store, date, date_ambiguous, subtotal, tax, discount, rounding, extracted_total, total_candidates
├── tests/                              # Unit tests cho toàn bộ các module
│   ├── __init__.py
│   ├── test_body_anchor.py             # Bộ unit test kiểm thử Pha 1 (Spatial Body Anchoring)
│   ├── test_build_lines.py             # Bộ unit test kiểm thử Pha 2 & hợp đồng build_lines(boxes)
│   └── test_header_footer.py           # Bộ unit test kiểm thử W1-04 extract_header_footer(lines)
├── main.py                             # Script chạy thử nghiệm trên tập data/*.txt -> xuất ra result/
├── pyproject.toml                      # Cấu hình project Python & pytest pythonpath = ["src"]
├── pytest.ini                          # Cấu hình đường dẫn pythonpath = src cho pytest
├── structure.md                        # Tài liệu mô tả cấu trúc thư mục và hợp đồng giao tiếp
├── README.md                           # Giới thiệu chung của repository
├── .gitignore                          # Danh sách các file/thư mục không đẩy lên Git
│
├── data/                               # [Ignored] Chứa các file OCR .txt dùng để phát triển/kiểm thử cục bộ
├── result/                             # [Ignored] Chứa kết quả chạy thực nghiệm từ main.py
├── idea/                               # [Ignored] Tài liệu khảo sát dữ liệu & thiết kế thuật toán (IDEA.md, idea_1.md)
└── task/                               # [Ignored] Ghi chú tiến độ từng task (task_01.md, task_02.md, ...)
```

---

## 2. Quy Ước `.gitignore`

Các thư mục phục vụ nghiên cứu cá nhân, dữ liệu cục bộ và môi trường chạy không được commit lên Git:
- `data/`: Dữ liệu OCR `.txt` cục bộ.
- `idea/`: Tài liệu phân tích, nháp ý tưởng (`IDEA.md`, `idea_1.md`).
- `task/`: Ghi chú tiến độ công việc (`task_01.md`, `task_02.md`).
- `result/`: Kết quả xuất ra khi chạy `main.py`.
- `.venv/`, `venv/`, `__pycache__/`, `*.py[oc]`, `.pytest_cache/`: Môi trường ảo và cache của Python.

---

## 3. Hợp Đồng Giao Tiếp Với Pipeline Chung (`src/stubs.py` & `src/pipeline.py`)

Pipeline chung của nhóm (`origin/feature/phuonganh-loader-normalizer`) tự động import 2 module của **Khôi** theo đường dẫn trong `src/`:

### 3.1. Stage `splitter` (W1-03)
- **Module:** `smart_receipt.semantic_splitter`
- **Hàm gọi:** `build_lines(boxes: List[dict]) -> List[Dict[str, Any]]`
- **Đầu vào (`boxes`):** Danh sách các box đã chuẩn hóa từ `loader.py`:
  ```python
  [
      {
          "text": "TAN WOON YANN",
          "bbox": [72, 25, 326, 64],  # [x_min, y_min, x_max, y_max] (int)
          "line_no": 1                # Số thứ tự dòng trong file gốc (1-based)
      },
      ...
  ]
  ```
- **Đầu ra (`List[SemanticLine]`):** Danh sách các dòng đã gom cụm, sắp xếp từ trên xuống dưới và gán nhãn vùng (`HEADER`, `BODY`, `FOOTER`):
  ```python
  [
      {
          "line_index": 0,
          "region": "HEADER",         # "HEADER" | "BODY" | "FOOTER"
          "text": "TAN WOON YANN",
          "boxes": [
              {"text": "TAN WOON YANN", "bbox": [72, 25, 326, 64], "line_no": 1}
          ]
      },
      ...
  ]
  ```

### 3.2. Stage `header_footer` (W1-04)
- **Module:** `smart_receipt.header_footer`
- **Hàm gọi:** `extract_header_footer(lines: List[dict]) -> Dict[str, Any]`
- **Đầu vào (`lines`):** Danh sách `SemanticLine` trả về từ `build_lines(boxes)`.
- **Đầu ra (`Dict[str, Any]`):**
  ```python
  {
      "store": "F&P PHARMACY",        # str hoặc None (không dùng "")
      "date": "03/04/18",             # str hoặc None (không dùng "")
      "date_ambiguous": True,         # bool (True nếu cả ngày và tháng đều <= 12 và khác nhau)
      "subtotal": 3260,               # int (đơn vị tiền nhỏ nhất: 32.60 -> 3260) hoặc None
      "tax": 0,                       # int (mặc định 0)
      "discount": 0,                  # int (mặc định 0)
      "rounding": 0,                  # int (mặc định 0)
      "extracted_total": 3260,        # int hoặc None
      "total_candidates": [3260],     # list[int] (sắp xếp theo độ ưu tiên từ dòng tổng cuối)
      "warnings": []                  # list[str] (tuỳ chọn)
  }
  ```

---

## 4. Hướng Dẫn Chạy Kiểm Thử & Thực Nghiệm

- **Chạy toàn bộ Unit Test:**
  ```bash
  python3 -m unittest discover -s tests -v
  ```
- **Chạy script thực nghiệm trên thư mục `data/` (xuất kết quả ra `result/`):**
  ```bash
  python3 main.py
  ```
