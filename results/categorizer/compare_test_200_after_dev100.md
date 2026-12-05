# So sánh mô hình COICOP (test_200_items.csv, split=test)

- Số dòng hàng hóa: 701 (loại 0 dòng không phải hàng hóa)
- Nhóm COICOP có trong nhãn thật: 01, 02, 03, 05, 06, 07, 09, 11, 13 (9/9) | Ngoài 9 nhóm: 08

| Mô hình | Accuracy | Known acc | Tỷ lệ Other | Macro-F1 | ms/dòng | Gửi LLM |
|---|---|---|---|---|---|---|
| M1 Rule thô (khớp nguyên từ) | 240/701 (34.2%) | 205/665 (30.8%) | 427/701 (60.9%) | 0.370 | 0.01 | 0 |
| M2 Rule v7 (ngữ cảnh + fuzzy OCR) | 377/701 (53.8%) | 343/665 (51.6%) | 275/701 (39.2%) | 0.525 | 0.20 | 0 |
| M3 ML (TF-IDF + LogReg) | 195/701 (27.8%) | 162/665 (24.4%) | 490/701 (69.9%) | 0.158 | 0.02 | 0 |
| M4 Agent thuần (Gemini mọi dòng) | 620/701 (88.4%) | 595/665 (89.5%) | 55/701 (7.8%) | 0.802 | 0.00 | 701/701 (0 mới) |
| M5 Hybrid (Rule v8 >=0.80 + Gemini) | 602/701 (85.9%) | 579/665 (87.1%) | 47/701 (6.7%) | 0.792 | 0.20 | 380/701 (0 mới) |

## F1 theo nhóm

| Nhóm | Support | M1 | M2 | M3 | M4 | M5 |
|---|---|---|---|---|---|---|
| 01 | 162 | 0.31 | 0.55 | 0.48 | 0.91 | 0.87 |
| 02 | 48 | 0.28 | 0.34 | 0.00 | 0.87 | 0.87 |
| 03 | 35 | 0.44 | 0.76 | 0.00 | 0.84 | 0.86 |
| 05 | 71 | 0.79 | 0.79 | 0.53 | 0.89 | 0.93 |
| 06 | 14 | 0.44 | 0.53 | 0.00 | 1.00 | 0.96 |
| 07 | 11 | 0.00 | 0.50 | 0.00 | 0.78 | 0.78 |
| 08 | 1 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 09 | 34 | 0.65 | 0.68 | 0.16 | 0.94 | 0.89 |
| 11 | 267 | 0.41 | 0.67 | 0.40 | 0.92 | 0.87 |
| 13 | 22 | 0.36 | 0.44 | 0.00 | 0.86 | 0.88 |

## Phân tách theo nguồn dữ liệu (Accuracy / Other)

| Nguồn | M1 | M2 | M3 | M4 | M5 |
|---|---|---|---|---|---|
| SROIE | 162/220 (73.6%) / Other 18.6% | 215/220 (97.7%) / Other 4.1% | 81/220 (36.8%) / Other 57.7% | 193/220 (87.7%) / Other 3.2% | 209/220 (95.0%) / Other 0.9% |
| WildReceipt | 78/481 (16.2%) / Other 80.2% | 162/481 (33.7%) / Other 55.3% | 114/481 (23.7%) / Other 75.5% | 427/481 (88.8%) / Other 10.0% | 393/481 (81.7%) / Other 9.4% |

> M3: huấn luyện trên 420 dòng dev (0.61s); 0 dòng dev trong bảng được chấm out-of-fold (5-fold). Không áp ngưỡng (chỉ argmax) accuracy = 340/701 (48.5%); phần chênh so với bảng là do ngưỡng 0.6 chuyển món sang Other.

> Macro-F1 = trung bình F1 của các nhóm COICOP có mẫu (không tính Other). Cỡ mẫu nhỏ nên khoảng tin cậy rộng; đo trên item rời, không có Receipt-level Majority Vote.
