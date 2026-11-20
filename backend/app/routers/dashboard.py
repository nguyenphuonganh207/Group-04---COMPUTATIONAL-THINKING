from fastapi import APIRouter, Depends

from .. import db
from ..deps import get_current_user
from ..schemas import MonthSummary

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=MonthSummary)
def summary(user: db.User = Depends(get_current_user)) -> MonthSummary:
    return MonthSummary(**db.get_month_summary(user.id))
