# Đánh giá Guardrail Final: Xóa bỏ '100% (8/8)' bằng 35 Mẫu Negative Phân tầng & 200 Đơn Test

## 1. Vì sao báo cáo cũ `8/8 = 100%` là con số nguy hiểm?
- 8 mẫu `neg_01..neg_08` đã được dùng để viết regex trong `checker.py` (`PROMO_DATE_RE` bắt đúng câu của `neg_07`, `REQUIRE_TOTAL = False`), và cỡ mẫu $n=8$ có khoảng tin cậy 95% rất rộng (`63.1%–100%`).
- Nhóm giữ 8 mẫu cũ làm **Dev Negatives** và xây dựng độc lập **27 mẫu Held-out Negatives mới** (`data/negative_samples/heldout/neg_09..neg_35`, **tổng 35 mẫu**) gồm 3 tầng độ khó: **Tier 1 (10 mẫu phi tài chính)**, **Tier 2 (10 mẫu tài chính nhưng không phải hóa đơn)**, và **Tier 3 (7 mẫu đối kháng Hard Negatives)**.

## 2. Bảng Đánh đổi Ngưỡng Guardrail (`min_score = 3/8 .. 7/8`)

| Ngưỡng | Recall SROIE (80 đơn) | Recall WildReceipt (120 đơn) | Recall Tổng 200 đơn | Chặn Dev Neg (8) | Chặn Held-out Neg (27) | Chặn Tổng 35 mẫu Negative |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **3/8** | 77/80 (96.2%) | 75/120 (62.5%) | 152/200 (76.0%) | 5/8 (62.5%) | 14/27 (51.9%) | **19/35 (54.3%)** |
| **4/8** | 77/80 (96.2%) | 61/120 (50.8%) | 138/200 (69.0%) | 7/8 (87.5%) | 18/27 (66.7%) | **25/35 (71.4%)** |
| **5/8** **(Chọn)** | 77/80 (96.2%) | 47/120 (39.2%) | 124/200 (62.0%) | 8/8 (100.0%) | 20/27 (74.1%) | **28/35 (80.0%)** |
| **6/8** | 77/80 (96.2%) | 44/120 (36.7%) | 121/200 (60.5%) | 8/8 (100.0%) | 21/27 (77.8%) | **29/35 (82.9%)** |
| **7/8** | 76/80 (95.0%) | 32/120 (26.7%) | 108/200 (54.0%) | 8/8 (100.0%) | 21/27 (77.8%) | **29/35 (82.9%)** |

## 3. Phân tích Chặn theo 3 Tầng Độ khó tại ngưỡng `5/8` (27 Held-out Negatives)

| Tầng mẫu âm tính | Chặn đúng / Tổng | Tỷ lệ chặn (Specificity) |
| :--- | :---: | :---: |
| Tier 1 (Easy) | 10/10 | 100.0% |
| Tier 2 (Medium) | 10/10 | 100.0% |
| Tier 3 (Hard Adversarial) | 0/7 | 0.0% |

## 4. Phân tích Ca Lọt Lưới (Failure Analysis tại ngưỡng `5/8`: 7/27 mẫu Held-out lọt)

- **`neg_29_b2b_price_quotation.txt`** (Tier 3 (Hard Adversarial), chấm `8/8`): cấu trúc hình học giống hệt hóa đơn bán lẻ (có đủ ngày, danh sách dòng có giá căn lề phải, từ khóa thuế và/hoặc `TOTAL`).
- **`neg_30_proforma_invoice.txt`** (Tier 3 (Hard Adversarial), chấm `8/8`): cấu trúc hình học giống hệt hóa đơn bán lẻ (có đủ ngày, danh sách dòng có giá căn lề phải, từ khóa thuế và/hoặc `TOTAL`).
- **`neg_31_purchase_order.txt`** (Tier 3 (Hard Adversarial), chấm `8/8`): cấu trúc hình học giống hệt hóa đơn bán lẻ (có đủ ngày, danh sách dòng có giá căn lề phải, từ khóa thuế và/hoặc `TOTAL`).
- **`neg_32_menu_updated_date_sst.txt`** (Tier 3 (Hard Adversarial), chấm `5/8`): cấu trúc hình học giống hệt hóa đơn bán lẻ (có đủ ngày, danh sách dòng có giá căn lề phải, từ khóa thuế và/hoặc `TOTAL`).
- **`neg_33_delivery_order_priced.txt`** (Tier 3 (Hard Adversarial), chấm `8/8`): cấu trúc hình học giống hệt hóa đơn bán lẻ (có đủ ngày, danh sách dòng có giá căn lề phải, từ khóa thuế và/hoặc `TOTAL`).
- **`neg_34_telecom_monthly_bill.txt`** (Tier 3 (Hard Adversarial), chấm `8/8`): cấu trúc hình học giống hệt hóa đơn bán lẻ (có đủ ngày, danh sách dòng có giá căn lề phải, từ khóa thuế và/hoặc `TOTAL`).
- **`neg_35_car_repair_estimate.txt`** (Tier 3 (Hard Adversarial), chấm `8/8`): cấu trúc hình học giống hệt hóa đơn bán lẻ (có đủ ngày, danh sách dòng có giá căn lề phải, từ khóa thuế và/hoặc `TOTAL`).

## 5. Phát hiện Giới hạn Liên miền (Cross-Domain Limitation trên 120 đơn WildReceipt)
- Trên **80 hóa đơn SROIE (Malaysia)**, Guardrail đạt Recall **`96.2%` (`77/80`)** ở ngưỡng `5/8` (chỉ từ chối 3 đơn thiếu dòng hàng rõ).
- Trên **120 hóa đơn WildReceipt (Mỹ – ảnh chụp thực tế bị nghiêng & mờ)**, Guardrail hiện tại chỉ đạt **`39.2%` (`47/120`)** do 3 nguyên nhân đo được trên 50 đơn `dev` WildReceipt: (1) hóa đơn Mỹ dùng chữ `TAX` thay vì `GST/VAT/SST`, (2) OCR chèn khoảng trắng trong giá tiền (`8 . 39`, `42 .80`) làm trượt `PRICE_END_RE`, và (3) một số ảnh bị mờ/ngược chữ mất từ khóa `TOTAL`.
- Đây là minh chứng trung thực về **Domain Shift ở Stage 3** tương đồng với kết quả của **Stage 6 (COICOP)**, và định hướng rõ cách nâng cấp Guardrail (mở rộng `TAX_KW_RE` sang `TAX`, cho phép khoảng trắng quanh dấu chấm thập phân, và thêm luật ngữ nghĩa chặn `QUOTATION` / `PRO-FORMA` / `PURCHASE ORDER` / `ESTIMATE`).
