from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routers import auth, dashboard, public, receipts
from .AddNewReceipt.receipts_router import router as receipt_parser_router

app = FastAPI(title="Smart Receipt API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

# Every router mounts under /api. To add a page's backend (receipts, budgets,
# reports, settings): create app/routers/<name>.py and include it below.
api = APIRouter(prefix="/api")
api.include_router(auth.router)
api.include_router(dashboard.router)
api.include_router(public.router)
api.include_router(receipts.router)
# api.include_router(receipts.router)   # next
# api.include_router(budgets.router)


@api.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(api)
app.include_router(receipt_parser_router)
