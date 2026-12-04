# So sánh mô hình COICOP (items_240_master_labeled.csv, split=test)

- Số dòng hàng hóa: 69 (loại 11 dòng không phải hàng hóa)
- Nhóm COICOP có trong nhãn thật: 01, 02, 05, 09, 11 (5/9)
- **Nhóm KHÔNG có mẫu nào (không đo được):** 03, 06, 07, 13

| Mô hình | Accuracy | Known acc | Tỷ lệ Other | Macro-F1 | ms/dòng | Gửi LLM |
|---|---|---|---|---|---|---|
| M1 Rule thô (khớp nguyên từ) | 44/69 (63.8%) | 42/63 (66.7%) | 13/69 (18.8%) | 0.680 | 0.02 | 0 |
| M2 Rule v7 (ngữ cảnh + fuzzy OCR) | 52/69 (75.4%) | 50/63 (79.4%) | 4/69 (5.8%) | 0.716 | 0.17 | 0 |
| M3 ML (TF-IDF + LogReg) | 29/69 (42.0%) | 27/63 (42.9%) | 32/69 (46.4%) | 0.561 | 0.04 | 0 |
| M4 Agent thuần (Gemini mọi dòng) | SKIPPED: thiếu SMART_RECEIPT_LLM=1 hoặc GEMINI_API_KEY | | | | | |
| M5 Hybrid (Rule + Gemini cho Other) | SKIPPED: thiếu SMART_RECEIPT_LLM=1 hoặc GEMINI_API_KEY | | | | | |

## F1 theo nhóm

| Nhóm | Support | M1 | M2 | M3 |
|---|---|---|---|---|
| 01 | 27 | 0.70 | 0.77 | 0.55 |
| 02 | 2 | 0.67 | 0.67 | 0.67 |
| 05 | 5 | 0.83 | 0.83 | 0.57 |
| 09 | 3 | 0.50 | 0.50 | 0.50 |
| 11 | 26 | 0.70 | 0.81 | 0.51 |

> M3: huấn luyện trên 122 dòng dev (0.33s); 0 dòng dev trong bảng được chấm out-of-fold (5-fold). Không áp ngưỡng (chỉ argmax) accuracy = 42/69 (60.9%); phần chênh so với bảng là do ngưỡng 0.6 chuyển món sang Other.

## Quét ngưỡng (M2 điểm luật vs M3 xác suất)

| Ngưỡng | M2 coverage | M2 acc/được gán | M3 coverage | M3 acc/được gán |
|---|---|---|---|---|
| 0.30 | 94.2% | 76.9% | 98.6% | 61.8% |
| 0.35 | 94.2% | 76.9% | 97.1% | 62.7% |
| 0.40 | 94.2% | 76.9% | 88.4% | 63.9% |
| 0.45 | 94.2% | 76.9% | 82.6% | 63.2% |
| 0.50 | 94.2% | 76.9% | 76.8% | 64.2% |
| 0.55 | 94.2% | 76.9% | 68.1% | 70.2% |
| 0.60 | 94.2% | 76.9% | 53.6% | 73.0% |
| 0.65 | 94.2% | 76.9% | 50.7% | 74.3% |
| 0.70 | 94.2% | 76.9% | 37.7% | 76.9% |
| 0.75 | 92.8% | 76.6% | 31.9% | 81.8% |
| 0.80 | 92.8% | 76.6% | 27.5% | 78.9% |
| 0.85 | 92.8% | 76.6% | 20.3% | 78.6% |
| 0.90 | 92.8% | 76.6% | 20.3% | 78.6% |

> Điểm luật của M2 rời rạc (0.65/0.70/0.75/0.90...), nên đường cong có bậc; xác suất M3 liên tục.

> Macro-F1 = trung bình F1 của các nhóm COICOP có mẫu (không tính Other). Cỡ mẫu nhỏ nên khoảng tin cậy rộng; đo trên item rời, không có Receipt-level Majority Vote.
