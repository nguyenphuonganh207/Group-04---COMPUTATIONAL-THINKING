#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

EXPLICIT_BE_PORT="${BACKEND_PORT:-}"
EXPLICIT_FE_PORT="${FRONTEND_PORT:-}"

# Load port overrides from .env if present and not already set in environment
if [[ -f .env ]]; then
  if [[ -z "$EXPLICIT_BE_PORT" ]]; then
    ENV_BE_PORT="$(grep -E '^[[:space:]]*BACKEND_PORT=' .env | tail -n 1 | cut -d= -f2- | tr -d '[:space:]"'\''' || true)"
    [[ -n "$ENV_BE_PORT" ]] && EXPLICIT_BE_PORT="$ENV_BE_PORT"
  fi
  if [[ -z "$EXPLICIT_FE_PORT" ]]; then
    ENV_FE_PORT="$(grep -E '^[[:space:]]*FRONTEND_PORT=' .env | tail -n 1 | cut -d= -f2- | tr -d '[:space:]"'\''' || true)"
    [[ -n "$ENV_FE_PORT" ]] && EXPLICIT_FE_PORT="$ENV_FE_PORT"
  fi
fi

port_in_use() {
  local port="$1"
  python3 -c "import socket, sys
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.settimeout(0.3)
rc = s.connect_ex(('127.0.0.1', int(sys.argv[1])))
s.close()
sys.exit(0 if rc == 0 else 1)" "$port" 2>/dev/null
}

find_free_port() {
  local start_port="$1"
  local p="$start_port"
  while port_in_use "$p"; do
    p=$((p + 1))
  done
  echo "$p"
}

echo "[1/4] Validating docker-compose.yml syntax..."
docker compose config -q
echo "  -> OK: docker compose config is valid."

if ! docker info >/dev/null 2>&1; then
  echo "ERROR: Cannot connect to Docker daemon. Ensure Docker is running and accessible." >&2
  exit 1
fi

BACKEND_PORT="${EXPLICIT_BE_PORT:-8000}"
FRONTEND_PORT="${EXPLICIT_FE_PORT:-5173}"

# Auto-select fallback ports if default ports are occupied by unrelated host containers/processes
OWN_BE_RUNNING="$(docker compose ps --status running -q backend 2>/dev/null || true)"
if [[ -z "$EXPLICIT_BE_PORT" && -z "$OWN_BE_RUNNING" ]] && port_in_use "$BACKEND_PORT"; then
  BACKEND_PORT="$(find_free_port 18000)"
  echo "  -> Notice: Host port 8000 is occupied by another service; using BACKEND_PORT=${BACKEND_PORT}."
fi

OWN_FE_RUNNING="$(docker compose ps --status running -q frontend 2>/dev/null || true)"
if [[ -z "$EXPLICIT_FE_PORT" && -z "$OWN_FE_RUNNING" ]] && port_in_use "$FRONTEND_PORT"; then
  FRONTEND_PORT="$(find_free_port 15173)"
  echo "  -> Notice: Host port 5173 is occupied by another service; using FRONTEND_PORT=${FRONTEND_PORT}."
fi

export BACKEND_PORT FRONTEND_PORT

echo "[2/4] Building and starting containers (docker compose up --build -d)..."
docker compose up --build -d

echo "[3/4] Waiting for backend container to become healthy (timeout: 30s)..."
BACKEND_CID="$(docker compose ps -q backend)"
if [[ -z "$BACKEND_CID" ]]; then
  echo "ERROR: Backend container not found." >&2
  docker compose ps >&2
  exit 1
fi

HEALTHY=0
for _ in $(seq 1 30); do
  STATUS="$(docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$BACKEND_CID" 2>/dev/null || echo "unknown")"
  if [[ "$STATUS" == "healthy" ]]; then
    HEALTHY=1
    break
  fi
  if [[ "$STATUS" == "unhealthy" ]]; then
    echo "ERROR: Backend container reported unhealthy." >&2
    docker compose logs --tail=50 backend >&2
    exit 1
  fi
  sleep 1
done

if [[ "$HEALTHY" -ne 1 ]]; then
  echo "ERROR: Timed out after 30s waiting for backend healthcheck (last status: ${STATUS:-unknown})." >&2
  docker compose ps >&2
  docker compose logs --tail=50 backend >&2
  exit 1
fi
echo "  -> OK: backend is healthy."

check_http_200() {
  local url="$1"
  local label="$2"
  local retries="${3:-15}"
  local code="000"

  for _ in $(seq 1 "$retries"); do
    if command -v curl >/dev/null 2>&1; then
      code="$(curl -s -o /dev/null -w '%{http_code}' "$url" || echo "000")"
    else
      code="$(python3 -c "import urllib.request, urllib.error
try:
    with urllib.request.urlopen('$url', timeout=3) as r:
        print(r.status)
except urllib.error.HTTPError as e:
    print(e.code)
except Exception:
    print('000')" || echo "000")"
    fi

    if [[ "$code" == "200" ]]; then
      echo "  -> OK [HTTP 200]: $label ($url)"
      return 0
    fi
    sleep 1
  done

  echo "ERROR [HTTP $code]: $label failed at $url" >&2
  docker compose ps >&2
  docker compose logs --tail=40 >&2
  return 1
}

echo "[4/4] Verifying HTTP 200 endpoints..."
check_http_200 "http://localhost:${BACKEND_PORT}/api/health" "Backend Health API" 5
check_http_200 "http://localhost:${BACKEND_PORT}/api/receipts/workspace" "Backend Workspace Pipeline API" 10
check_http_200 "http://localhost:${FRONTEND_PORT}/" "Frontend Vite React App" 20

if [[ "${SMOKE_TEARDOWN:-0}" == "1" ]]; then
  echo "Stopping smoke test stack (SMOKE_TEARDOWN=1)..."
  docker compose down
fi

echo "SUCCESS: Smart Receipt Docker stack passed all smoke checks!"
