from contextlib import asynccontextmanager
import os
import sys
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# Đảm bảo import được src/pipeline, src/categorizer, src/guardrail
ROOT_DIR = Path(__file__).resolve().parents[2]
for p in (ROOT_DIR, ROOT_DIR / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from .config import settings
from .database import init_db
from .routers import auth, dashboard, public, receipts
from .AddNewReceipt.receipts_router import router as receipt_parser_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Smart Receipt API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

api = APIRouter(prefix="/api")
api.include_router(auth.router)
api.include_router(dashboard.router)
api.include_router(public.router)
api.include_router(receipts.router)


@api.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(api)
app.include_router(receipt_parser_router)


def _resolve_frontend_dist() -> Path | None:
    env_dir = os.getenv("FRONTEND_DIST_DIR", "").strip()
    candidates = [Path(env_dir)] if env_dir else []
    candidates.append(ROOT_DIR / "frontend" / "dist")
    for cand in candidates:
        if (cand / "index.html").is_file():
            return cand
    return None


FRONTEND_DIST = _resolve_frontend_dist()
STATIC_INDEX = Path(__file__).resolve().parent / "static" / "index.html"

if FRONTEND_DIST is not None and (FRONTEND_DIST / "assets").is_dir():
    app.mount(
        "/assets",
        StaticFiles(directory=str(FRONTEND_DIST / "assets")),
        name="frontend-assets",
    )


@app.get("/", include_in_schema=False)
def serve_dashboard():
    if FRONTEND_DIST is not None:
        return FileResponse(FRONTEND_DIST / "index.html")
    return FileResponse(STATIC_INDEX)


@app.get("/{full_path:path}", include_in_schema=False)
def serve_spa_fallback(full_path: str):
    if full_path.startswith("api/") or full_path == "api":
        raise HTTPException(status_code=404, detail="Not Found")
    if FRONTEND_DIST is None:
        raise HTTPException(status_code=404, detail="Not Found")
    target = (FRONTEND_DIST / full_path).resolve()
    try:
        target.relative_to(FRONTEND_DIST.resolve())
    except ValueError:
        raise HTTPException(status_code=404, detail="Not Found")
    if target.is_file():
        return FileResponse(target)
    return FileResponse(FRONTEND_DIST / "index.html")
