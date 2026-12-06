# ==============================================================================
# Smart Receipt — Single-Container Cloud Production Image (Render / Railway / Fly)
# Stage 1 builds the React/Vite static bundle; Stage 2 serves both /api and SPA.
# ==============================================================================
FROM node:20-alpine AS frontend-builder

WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
ARG VITE_API_BASE_URL=/api
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}
RUN npm run build

FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app:/app/src \
    APP_DATA_DIR=/app/app_data \
    SMART_RECEIPT_LEARNED_RULES=/app/app_data/learned_rules.json \
    SMART_RECEIPT_LLM=1 \
    SMART_RECEIPT_LLM_MIN_INTERVAL=1 \
    SMART_RECEIPT_LLM_MAX_ATTEMPTS=2 \
    SMART_RECEIPT_LLM_RETRY_DELAY=3 \
    FRONTEND_DIST_DIR=/app/frontend/dist \
    PORT=8000

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY src/ ./src/
COPY backend/ ./backend/
COPY data/ ./data/
COPY raw/ ./raw/
COPY --from=frontend-builder /frontend/dist ./frontend/dist

RUN mkdir -p /app/app_data

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", \"8000\")}/api/health')"

CMD ["sh", "-c", "uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
