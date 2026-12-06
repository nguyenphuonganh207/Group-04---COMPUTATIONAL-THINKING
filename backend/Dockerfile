FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app:/app/src \
    APP_DATA_DIR=/app/app_data

# Install Python dependencies first to leverage Docker layer cache
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# Copy core pipeline, FastAPI backend, and filtered startup/negative samples
COPY src/ ./src/
COPY backend/ ./backend/
COPY data/ ./data/
COPY raw/ ./raw/

# Prepare persistent application data directory (mounted via Docker volume)
RUN mkdir -p /app/app_data

EXPOSE 8000

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
