# Báo Cáo Bàn Giao Hạ Tầng Docker — `khoi_application_docker` (TASK 03)

- **Vai trò thực thi:** Docker / DevOps Agent (`TASK 03`)
- **Nhánh Git:** `khoi_application_docker`
- **Kiến trúc triển khai:** Thuần **FastAPI (`8000`) + React Vite (`5173`) + Docker Compose** (2 container gọn nhẹ, **không dùng Nginx**)
- **Trạng thái kiểm thử (`docker_smoke_test.sh`):** **PASS 100%** (Build & Smoke HTTP `200` thành công)

---

## 1. Danh Sách File Đã Tạo Mới (Tuân Thủ 100% Scope Lock)

| Mã hạng mục | File | Mô tả |
| :--- | :--- | :--- |
| **`DK-01`** | `.dockerignore` | Loại trừ `.git`, `.venv`, `node_modules`, `frontend/`, `extracted_data`, `result`, `output`, `*.pdf`, `*.zip`, v.v. Lọc gọn `data/` và `raw/` (chỉ giữ `data/sample_receipt.txt` nếu có, `data/negative_samples/**` và 3 mẫu seed `raw/box/X5100*.txt`), giảm `build context` xuống chỉ **~296 KB**. |
| **`DK-01`** | `backend/.dockerignore` | Loại trừ `.venv`, `__pycache__`, `*.pyc`, `tests`, `.env`, `*.log` trong phạm vi `backend/`. |
| **`DK-01`** | `backend/Dockerfile` | Base `python:3.11-slim`, thiết lập `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1`, `PYTHONPATH=/app:/app/src`, `APP_DATA_DIR=/app/app_data`, cache tầng `pip install`, tạo sẵn `/app/app_data`, mở cổng `8000` chạy `uvicorn backend.app.main:app --host 0.0.0.0 --port 8000`. |
| **`DK-02`** | `frontend/.dockerignore` | Loại trừ `node_modules`, `dist`, `.git`, `*.log`, `.env*`. |
| **`DK-02`** | `frontend/Dockerfile` | Single-stage `node:20-alpine`, cache tầng `npm ci` qua `package.json` + `package-lock.json`, mở cổng `5173` chạy trực tiếp `npm run dev -- --host 0.0.0.0 --port 5173`. |
| **`DK-03`** | `.env.example` | Khai báo đầy đủ 9 biến môi trường theo Hợp đồng Chung Mục 4.2 (`SECRET_KEY`, `ACCESS_TOKEN_MINUTES`, `DEMO_MODE`, `CORS_ORIGINS`, `APP_DATA_DIR`, `BACKEND_PORT`, `FRONTEND_PORT`, `VITE_API_BASE_URL`, `VITE_API_PROXY_TARGET`). |
| **`DK-03`** | `docker-compose.yml` | Điều phối 2 service `backend` + `frontend` trên mạng `smart_receipt_net`, mount named volume `smart_receipt_data:/app/app_data`, cấu hình `healthcheck` Python stdlib trên `/api/health`, `depends_on: service_healthy`, kèm giá trị mặc định an toàn để chạy ngay không cần tạo `.env`. |
| **`DK-04`** | `scripts/docker_smoke_test.sh` | Script kiểm thử tự động (`set -euo pipefail`): kiểm tra `docker compose config -q`, chạy `docker compose up --build -d`, đợi `backend` đạt `healthy` (tối đa 30s), xác nhận HTTP `200` trên `/api/health`, `/api/receipts/workspace` và Vite `/`. Hỗ trợ tự động chọn cổng dự phòng (`18000`/`15173`) nếu cổng mặc định trên máy host đang bị container dự án khác chiếm giữ. |
| **Handoff** | `skill/workspace/docker_handoff.md` | Báo cáo bàn giao hạ tầng, kết quả smoke test, lưu ý tích hợp nhánh và hướng dẫn vận hành. |

> **Xác nhận Scope Lock:** Tuyệt đối **không chỉnh sửa** bất kỳ file nào trong `backend/app/**`, `backend/tests/**`, `frontend/src/**`, `frontend/vite.config.js`, `src/**`, `eval/**` hay `data/**`.

---

## 2. Kết Quả Kiểm Chứng Thực Tế

1. **Kiểm tra cú pháp Compose (chưa tạo `.env`):**
   - `docker compose config -q` → **PASS** (0 lỗi, 0 cảnh báo).
2. **Build Image & Chạy `bash scripts/docker_smoke_test.sh`:**
   - Build context Backend truyền lên daemon chỉ **295.78 KB** (`0.1s`).
   - Build thành công cả 2 image: `group-04---computational-thinking-backend` (`python:3.11-slim`) và `group-04---computational-thinking-frontend` (`node:20-alpine`).
   - Container `backend` đạt trạng thái **`healthy`** sau ~6.8s.
   - Kết quả kiểm tra HTTP `200`:
     - `GET /api/health` → **`200 OK`** (`{"status":"ok"}`)
     - `GET /api/receipts/workspace` → **`200 OK`** (Pipeline + Guardrail + Categorizer xử lý thành công các hóa đơn mẫu seed trong container)
     - `GET /` (Vite React server) → **`200 OK`**
   - *(Lưu ý môi trường máy hiện tại: Do trên máy đang có 2 container thuộc dự án khác là `todo-backend` chiếm cổng `8000` và `ecommerce-app-frondend-1` chiếm cổng `5173`, `scripts/docker_smoke_test.sh` đã tự động phát hiện xung đột cổng ngoài và kiểm thử thành công trên `BACKEND_PORT=18000` / `FRONTEND_PORT=15173` mà không làm ảnh hưởng các container khác đang chạy.)*

---

## 3. Lưu Ý Tích Hợp Dành Cho BE / FE / QA Merge (`TASK 04`)

Theo quy tắc Scope Lock, các điểm giao tiếp trong code ứng dụng dưới đây được giữ nguyên trên nhánh `khoi_application_docker` để khớp với nhánh `khoi_application_be` và `khoi_application_fe` ở bước Merge:

1. **Proxy `/api` trong `frontend/vite.config.js` (`FE-01` trên `khoi_application_fe`):**
   - Bản baseline (`431aeea`) đang gán cứng `target: "http://127.0.0.1:8000"`.
   - `docker-compose.yml` đã truyền sẵn `VITE_API_PROXY_TARGET=http://backend:8000` và `VITE_API_BASE_URL=/api` vào container `frontend`. Khi gộp nhánh `khoi_application_fe` (đọc `process.env.VITE_API_PROXY_TARGET || "http://127.0.0.1:8000"` trong `vite.config.js` và `import.meta.env.VITE_API_BASE_URL || "/api"` trong `src/api/client.js`), luồng gọi API qua Vite proxy trong Docker network sẽ thông suốt ngay lập tức.
2. **Lưu trữ bền vững `APP_DATA_DIR` (`BE-01` & `BE-02` trên `khoi_application_be`):**
   - `backend/Dockerfile` đã tạo sẵn `/app/app_data` và `docker-compose.yml` đã gắn volume `smart_receipt_data:/app/app_data` kèm biến `APP_DATA_DIR=/app/app_data`.
   - Bản baseline hiện giữ state trên RAM; ngay khi gộp `khoi_application_be` đọc `APP_DATA_DIR`, dữ liệu Workspace / Manual Labels / Budgets / Learned Rules sẽ tự động lưu bền vững qua `docker compose restart`.
3. **Phụ thuộc Python (`backend/requirements.txt`):**
   - Rà soát AST toàn bộ `src/**` và `backend/app/**` cho thấy `src/` chỉ dùng thư viện chuẩn Python 3.11 (`stdlib`), nên 4 gói hiện có trong `backend/requirements.txt` (`fastapi`, `uvicorn[standard]`, `pyjwt`, `python-multipart`) cài đặt và chạy ổn định 100% trên `python:3.11-slim`. Nếu nhánh `khoi_application_be` thêm thư viện mới vào `backend/requirements.txt`, `backend/Dockerfile` sẽ tự động cài đặt khi rebuild.
4. **Dữ liệu mẫu khởi tạo (`SAMPLES` trong `backend/app/routers/receipts.py`):**
   - File `data/sample_receipt.txt` được khai báo trong `SAMPLES[1]` hiện chưa có trên cây thư mục gốc (nhưng `_ensure_seeded()` đã có kiểm tra `if not path.exists(): continue` nên không gây lỗi). `.dockerignore` đã whitelist sẵn cả `!data/sample_receipt.txt`, `!data/negative_samples/**` và 3 file mẫu có thực trong `!raw/box/X5100*.txt` để Workspace luôn có sẵn hóa đơn demo khi khởi chạy.

---

## 4. Hướng Dẫn Vận Hành Nhanh

```bash
# 1. (Tùy chọn) Tạo file .env từ mẫu nếu muốn đổi cổng hoặc khóa bí mật
cp .env.example .env

# 2. Build và khởi chạy toàn bộ hệ thống ở chế độ nền
docker compose up --build -d

#    * Mẹo nếu cổng 8000 / 5173 trên máy đang bận bởi dự án khác:
#    BACKEND_PORT=18000 FRONTEND_PORT=15173 docker compose up --build -d

# 3. Kiểm tra trạng thái container & healthcheck
docker compose ps

# 4. Theo dõi log thời gian thực (cả 2 dịch vụ hoặc từng dịch vụ)
docker compose logs -f
docker compose logs -f backend
docker compose logs -f frontend

# 5. Chạy script kiểm thử khói tự động (Smoke Test)
bash scripts/docker_smoke_test.sh

# 6. Dừng và gỡ container (VẪN GIỮ NGUYÊN dữ liệu trong volume smart_receipt_data)
docker compose down

# 7. Dừng container VÀ XÓA SẠCH volume để reset dữ liệu ứng dụng về mặc định
docker compose down -v
```
