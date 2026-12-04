# So sánh mô hình COICOP (items_240_master_labeled.csv, split=dev)

- Số dòng hàng hóa: 130 (loại 30 dòng không phải hàng hóa)
- Nhóm COICOP có trong nhãn thật: 01, 02, 05, 06, 07, 09, 11, 13 (8/9)
- **Nhóm KHÔNG có mẫu nào (không đo được):** 03

| Mô hình | Accuracy | Known acc | Tỷ lệ Other | Macro-F1 | ms/dòng | Gửi LLM |
|---|---|---|---|---|---|---|
| M1 Rule thô (khớp nguyên từ) | 112/130 (86.2%) | 109/122 (89.3%) | 12/130 (9.2%) | 0.960 | 0.02 | 0 |
| M2 Rule v7 (ngữ cảnh + fuzzy OCR) | 124/130 (95.4%) | 121/122 (99.2%) | 3/130 (2.3%) | 0.991 | 0.18 | 0 |
| M3 ML (TF-IDF + LogReg) | 73/130 (56.2%) | 70/122 (57.4%) | 51/130 (39.2%) | 0.541 | 0.03 | 0 |
| M4 Agent thuần (Gemini mọi dòng) | SKIPPED: thiếu SMART_RECEIPT_LLM=1 hoặc GEMINI_API_KEY | | | | | |
| M5 Hybrid (Rule + Gemini cho Other) | SKIPPED: thiếu SMART_RECEIPT_LLM=1 hoặc GEMINI_API_KEY | | | | | |

## F1 theo nhóm

| Nhóm | Support | M1 | M2 | M3 |
|---|---|---|---|---|
| 01 | 56 | 0.93 | 0.96 | 0.73 |
| 02 | 5 | 1.00 | 1.00 | 0.33 |
| 05 | 8 | 1.00 | 1.00 | 0.55 |
| 06 | 5 | 1.00 | 1.00 | 0.57 |
| 07 | 6 | 1.00 | 1.00 | 1.00 |
| 09 | 7 | 1.00 | 1.00 | 0.44 |
| 11 | 34 | 0.75 | 0.97 | 0.70 |
| 13 | 1 | 1.00 | 1.00 | 0.00 |

> M3: huấn luyện trên 122 dòng dev (0.09s); 122 dòng dev trong bảng được chấm out-of-fold (5-fold). Không áp ngưỡng (chỉ argmax) accuracy = 99/130 (76.2%); phần chênh so với bảng là do ngưỡng 0.6 chuyển món sang Other.

## Quét ngưỡng (M2 điểm luật vs M3 xác suất)

| Ngưỡng | M2 coverage | M2 acc/được gán | M3 coverage | M3 acc/được gán |
|---|---|---|---|---|
| 0.30 | 97.7% | 95.3% | 97.7% | 77.2% |
| 0.35 | 97.7% | 95.3% | 94.6% | 78.0% |
| 0.40 | 97.7% | 95.3% | 85.4% | 82.0% |
| 0.45 | 97.7% | 95.3% | 77.7% | 85.1% |
| 0.50 | 97.7% | 95.3% | 73.8% | 86.5% |
| 0.55 | 97.7% | 95.3% | 67.7% | 89.8% |
| 0.60 | 97.7% | 95.3% | 60.8% | 88.6% |
| 0.65 | 97.7% | 95.3% | 52.3% | 89.7% |
| 0.70 | 97.7% | 95.3% | 46.9% | 90.2% |
| 0.75 | 97.7% | 95.3% | 41.5% | 88.9% |
| 0.80 | 96.9% | 95.2% | 37.7% | 89.8% |
| 0.85 | 96.9% | 95.2% | 35.4% | 89.1% |
| 0.90 | 96.9% | 95.2% | 28.5% | 89.2% |

> Điểm luật của M2 rời rạc (0.65/0.70/0.75/0.90...), nên đường cong có bậc; xác suất M3 liên tục.

> Macro-F1 = trung bình F1 của các nhóm COICOP có mẫu (không tính Other). Cỡ mẫu nhỏ nên khoảng tin cậy rộng; đo trên item rời, không có Receipt-level Majority Vote.
