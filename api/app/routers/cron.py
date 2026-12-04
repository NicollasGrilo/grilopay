from fastapi import APIRouter, Depends, Header, HTTPException
from sqlmodel import Session, select, update

from app.core.config import settings
from app.core.db import get_session
from app.models import Recurrence, Transaction
from app.models.enums import Source, Status
from app.services.dates import today_br
from app.services.recurrences import generate, horizon

router = APIRouter(prefix="/cron", tags=["Infra"], include_in_schema=False)


def check_secret(authorization: str = Header(default="")):
    if not settings.cron_secret or authorization != f"Bearer {settings.cron_secret}":
        raise HTTPException(401)


@router.get("/daily", dependencies=[Depends(check_secret)])
def daily(db: Session = Depends(get_session)):
    today = today_br()

    created = 0
    for rec in db.exec(select(Recurrence).where(Recurrence.active == True)).all():
        created += generate(db, rec, horizon(today))

    auto_ids = select(Recurrence.id).where(Recurrence.auto_confirm == True)
    result = db.exec(
        update(Transaction)
        .where(
            Transaction.source == Source.recurrence.value,
            Transaction.status == Status.planned.value,
            Transaction.occurred_on <= today,
            Transaction.recurrence_id.in_(auto_ids),
        )
        .values(status=Status.confirmed.value)
    )

    db.commit()
    return {"generated": created, "auto_confirmed": result.rowcount}