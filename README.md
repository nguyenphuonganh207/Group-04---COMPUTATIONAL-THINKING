# Group-04---COMPUTATIONAL-THINKING
This repository is Group 04's Project for Computational Thinking Course in Semester 1, 2026-2027.

---

## Hướng dẫn cài đặt và chạy bằng Docker

### 1. Yêu cầu cài đặt
- **Git** để tải mã nguồn.
- **Docker** và **Docker Compose v2**:
  - **Windows / macOS:** Cài [Docker Desktop](https://www.docker.com/products/docker-desktop/) và mở ứng dụng cho tới khi Docker chạy.
  - **Linux:** Cài Docker Engine + plugin `docker-compose-plugin`.
- Kiểm tra cài đặt thành công:
  ```bash
  docker --version
  docker compose version
  ```

### 2. Tải mã nguồn & cấu hình môi trường
```bash
git clone <URL_REPO>
cd Group-04---COMPUTATIONAL-THINKING
```

*(Tùy chọn)* Dự án có sẵn giá trị mặc định để chạy ngay không cần cấu hình thêm. Nếu muốn tùy chỉnh cổng, Google Sign-In (`GOOGLE_CLIENT_ID`) hoặc kết nối Supabase (`DATABASE_URL`), tạo file `.env` từ mẫu:
```bash
cp .env.example .env
cp backend/.env.example backend/.env
```

### 3. Build và khởi chạy ứng dụng
Chạy lệnh sau tại thư mục gốc dự án:
```bash
docker compose up --build -d
```

> **Lưu ý nếu cổng `8000` hoặc `5173` trên máy đang bị ứng dụng khác chiếm dụng:**
> ```bash
> BACKEND_PORT=18000 FRONTEND_PORT=15173 docker compose up --build -d
> ```

### 4. Truy cập ứng dụng
Sau khi container khởi động xong (khoảng 10–20 giây):
- **Frontend (Web App):** http://localhost:5173
- **Backend API (Healthcheck):** http://localhost:8000/api/health
- **Tài khoản Demo mặc định:** `alex.morgan@example.com` / `demopassword` *(hoặc bấm nút Demo trên trang đăng nhập)*

### 5. Các lệnh Docker thường dùng
```bash
# Kiểm tra trạng thái container
docker compose ps

# Xem log thời gian thực
docker compose logs -f

# Dừng ứng dụng (giữ nguyên dữ liệu đã lưu)
docker compose down

# Dừng ứng dụng và xóa toàn bộ dữ liệu volume để reset về mặc định
docker compose down -v
```

---

## Hướng dẫn Deploy Production (Docker Prod & Cloud lên mạng)

### Cách 1 — Deploy lên mạng miễn phí (1-Click trên Render.com / Railway)
Dự án đã có sẵn `Dockerfile` (single-container multi-stage: build sẵn React/Vite + serve cả Web SPA lẫn FastAPI `/api` trên cùng một HTTPS URL) và `render.yaml`:
1. Truy cập [Render Dashboard](https://dashboard.render.com/) → **New +** → **Blueprint** → chọn repo GitHub `Group-04---COMPUTATIONAL-THINKING` (nhánh `main`).
2. Render tự đọc `render.yaml`, tự sinh `SECRET_KEY` ngẫu nhiên và build Docker image.
3. *(Tùy chọn)* Nhập thêm biến môi trường trong bảng Render Environment:
   - `DATABASE_URL`: URI PostgreSQL Session Pooler của Supabase (để trống vẫn chạy ổn bằng SQLite).
   - `GOOGLE_CLIENT_ID`: Google OAuth Web Client ID (nếu dùng đăng nhập Google; nhớ thêm domain `https://<app>.onrender.com` vào Authorized JavaScript origins).
   - `GEMINI_API_KEY`: API key Gemini để bật chế độ Hybrid LLM online (nếu để trống, hệ thống tự fallback mượt về Rule v8 + `learned_rules.json`).
4. Sau ~2–3 phút build xong, mở trực tiếp link HTTPS của Render (healthcheck: `/api/health`).

### Cách 2 — Chạy Docker Production 2-Container (Nginx + Uvicorn) trên VPS / máy cục bộ
```bash
cp .env.prod.example .env.prod
# Điền SECRET_KEY mạnh (và DATABASE_URL / GOOGLE_CLIENT_ID / GEMINI_API_KEY nếu dùng)
docker compose -f docker-compose.prod.yml --env-file .env.prod up --build -d
```
Truy cập ứng dụng production tại `http://localhost:8080` (Nginx tự serve React static nén gzip và reverse-proxy `/api/` sang FastAPI backend).


