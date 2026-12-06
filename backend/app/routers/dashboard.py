from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import db as demo_db
from ..database import get_db
from ..deps import get_current_user, use_db_store
from ..models import User
from ..schemas import MonthSummary
from ..services import receipt_db_service as db_svc
from . import receipts

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=MonthSummary)
def summary(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MonthSummary:
    if use_db_store(user):
        ws_summary = db_svc.get_user_workspace(db, user.id).get("summary") or {}
        return MonthSummary(
            month=str(ws_summary.get("month", "November 2026")),
            total_spent_cents=int(ws_summary.get("total_spent_cents", 0)),
            receipts_count=int(ws_summary.get("total_receipts", 0)),
            budget_left_cents=int(ws_summary.get("budget_left_cents", 0)),
        )

    ws_summary = receipts.get_workspace(user=user, db=db).get("summary")
    if ws_summary:
        return MonthSummary(
            month=str(ws_summary.get("month", "November 2026")),
            total_spent_cents=int(ws_summary.get("total_spent_cents", 0)),
            receipts_count=int(ws_summary.get("total_receipts", 0)),
            budget_left_cents=int(ws_summary.get("budget_left_cents", 0)),
        )
    return MonthSummary(**demo_db.get_month_summary(str(user.id)))


