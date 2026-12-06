from fastapi import APIRouter

from .. import db
from ..schemas import MonthSummary

router = APIRouter(prefix="/public", tags=["public"])


@router.get("/preview", response_model=MonthSummary)
def preview() -> MonthSummary:
    """Sample figures for the 'A clearer picture' card on the login page.

    Unauthenticated on purpose and always returns demo data, never a real user's.
    """
    return MonthSummary(**db.get_month_summary("u_demo"))
