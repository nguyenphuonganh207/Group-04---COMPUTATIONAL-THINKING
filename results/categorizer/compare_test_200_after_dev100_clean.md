# So sánh mô hình COICOP (test_200_items.csv, split=test)

- Số dòng hàng hóa: 617 (loại 0 dòng không phải hàng hóa)
- Nhóm COICOP có trong nhãn thật: 01, 02, 03, 05, 06, 07, 09, 11, 13 (9/9) | Ngoài 9 nhóm: 08

| Mô hình | Accuracy | Known acc | Tỷ lệ Other | Macro-F1 | ms/dòng | Gửi LLM |
|---|---|---|---|---|---|---|
| M1 Rule thô (khớp nguyên từ) | 181/617 (29.3%) | 146/581 (25.1%) | 413/617 (66.9%) | 0.325 | 0.01 | 0 |
| M2 Rule v7 (ngữ cảnh + fuzzy OCR) | 295/617 (47.8%) | 261/581 (44.9%) | 274/617 (44.4%) | 0.490 | 0.24 | 0 |
| M3 ML (TF-IDF + LogReg) | 164/617 (26.6%) | 131/581 (22.5%) | 448/617 (72.6%) | 0.158 | 0.05 | 0 |
| M4 Agent thuần (Gemini mọi dòng) | 544/617 (88.2%) | 519/581 (89.3%) | 52/617 (8.4%) | 0.808 | 0.00 | 617/617 (0 mới) |
| M5 Hybrid (Rule v8 >=0.80 + Gemini) | 520/617 (84.3%) | 497/581 (85.5%) | 47/617 (7.6%) | 0.784 | 0.21 | 377/617 (0 mới) |

## F1 theo nhóm

| Nhóm | Support | M1 | M2 | M3 | M4 | M5 |
|---|---|---|---|---|---|---|
| 01 | 132 | 0.16 | 0.43 | 0.45 | 0.90 | 0.84 |
| 02 | 45 | 0.20 | 0.26 | 0.00 | 0.89 | 0.87 |
| 03 | 32 | 0.36 | 0.73 | 0.00 | 0.86 | 0.85 |
| 05 | 66 | 0.77 | 0.78 | 0.57 | 0.92 | 0.93 |
| 06 | 14 | 0.44 | 0.53 | 0.00 | 1.00 | 0.96 |
| 07 | 11 | 0.00 | 0.50 | 0.00 | 0.78 | 0.78 |
| 08 | 1 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 09 | 30 | 0.60 | 0.63 | 0.18 | 0.93 | 0.88 |
| 11 | 228 | 0.36 | 0.60 | 0.38 | 0.92 | 0.85 |
| 13 | 22 | 0.36 | 0.44 | 0.00 | 0.88 | 0.88 |

## Phân tách theo nguồn dữ liệu (Accuracy / Other)

| Nguồn | M1 | M2 | M3 | M4 | M5 |
|---|---|---|---|---|---|
| SROIE | 103/136 (75.7%) / Other 19.9% | 133/136 (97.8%) / Other 5.9% | 50/136 (36.8%) / Other 62.5% | 117/136 (86.0%) / Other 2.9% | 127/136 (93.4%) / Other 1.5% |
| WildReceipt | 78/481 (16.2%) / Other 80.2% | 162/481 (33.7%) / Other 55.3% | 114/481 (23.7%) / Other 75.5% | 427/481 (88.8%) / Other 10.0% | 393/481 (81.7%) / Other 9.4% |

> M3: huấn luyện trên 420 dòng dev (0.62s); 0 dòng dev trong bảng được chấm out-of-fold (5-fold). Không áp ngưỡng (chỉ argmax) accuracy = 289/617 (46.8%); phần chênh so với bảng là do ngưỡng 0.6 chuyển món sang Other.

> Macro-F1 = trung bình F1 của các nhóm COICOP có mẫu (không tính Other). Cỡ mẫu nhỏ nên khoảng tin cậy rộng; đo trên item rời, không có Receipt-level Majority Vote.
