from fastapi import APIRouter, Depends

from .. import db
from ..deps import get_current_user
from ..models import User
from ..schemas import MonthSummary
from . import receipts

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=MonthSummary)
def summary(user: User = Depends(get_current_user)) -> MonthSummary:
    ws_summary = receipts.get_workspace().get("summary")
    if ws_summary:
        return MonthSummary(
            month=str(ws_summary.get("month", "November 2026")),
            total_spent_cents=int(ws_summary.get("total_spent_cents", 0)),
            receipts_count=int(ws_summary.get("total_receipts", 0)),
            budget_left_cents=int(ws_summary.get("budget_left_cents", 0)),
        )
    return MonthSummary(**db.get_month_summary(str(user.id)))


