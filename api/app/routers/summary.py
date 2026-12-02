from fastapi import APIRouter, Query

from app.core.deps import DB, UserId
from app.services.dates import month_start, parse_month, today_br
from app.services.summary import build_summary

router = APIRouter(tags=["Resumo"])


@router.get("/summary")
def summary(db: DB, user_id: UserId, month: str | None = Query(None, pattern=r"^\d{4}-\d{2}$")):
    target = parse_month(month) if month else month_start(today_br())
    return build_summary(db, user_id, target)