import uuid

from fastapi import APIRouter, HTTPException
from sqlmodel import Session, delete, select, update

from app.core.deps import DB, UserId
from app.models import Recurrence, Transaction
from app.models.enums import Status
from app.schemas.recurrence import RecurrenceCreate, RecurrenceRead, RecurrenceUpdate
from app.services.dates import today_br
from app.services.recurrences import generate, horizon
from app.services.transactions import check_category, load_account

router = APIRouter(prefix="/recurrences", tags=["Recorrências"])


def _get_or_404(db: Session, rec_id: uuid.UUID) -> Recurrence:
    rec = db.get(Recurrence, rec_id)
    if not rec:
        raise HTTPException(404, "Recurrence not found")
    return rec


def _future_planned(rec_id: uuid.UUID):
    return (
        Transaction.recurrence_id == rec_id,
        Transaction.status == Status.planned.value,
        Transaction.occurred_on >= today_br(),
    )


@router.get("", response_model=list[RecurrenceRead])
def list_recurrences(db: DB, user_id: UserId):
    return db.exec(
        select(Recurrence).where(Recurrence.user_id == user_id).order_by(Recurrence.day_of_month)
    ).all()


@router.post("", status_code=201)
def create_recurrence(data: RecurrenceCreate, db: DB, user_id: UserId):
    load_account(db, data.account_id)
    check_category(db, data.category_id, data.kind.value)

    rec = Recurrence(**data.model_dump(), user_id=user_id)
    rec.kind = data.kind.value
    rec.business_day_rule = data.business_day_rule.value
    db.add(rec)
    db.flush()

    created = generate(db, rec, horizon(today_br()))
    db.commit()
    db.refresh(rec)
    return {"recurrence": RecurrenceRead.model_validate(rec, from_attributes=True), "generated": created}


@router.patch("/{rec_id}", response_model=RecurrenceRead)
def update_recurrence(rec_id: uuid.UUID, data: RecurrenceUpdate, db: DB, apply_to_future: bool = False):
    rec = _get_or_404(db, rec_id)
    changes = data.model_dump(exclude_unset=True)
    if "category_id" in changes:
        check_category(db, changes["category_id"], rec.kind)
    for field, value in changes.items():
        setattr(rec, field, value)

    if apply_to_future:
        values = {k: v for k, v in changes.items() if k in ("description", "amount", "category_id")}
        if values:
            db.exec(update(Transaction).where(*_future_planned(rec.id)).values(**values))
    if "end_date" in changes and rec.end_date:
        db.exec(delete(Transaction).where(*_future_planned(rec.id), Transaction.occurred_on > rec.end_date))

    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.delete("/{rec_id}", status_code=204)
def stop_recurrence(rec_id: uuid.UUID, db: DB):
    rec = _get_or_404(db, rec_id)
    rec.active = False
    db.exec(delete(Transaction).where(*_future_planned(rec.id)))
    db.add(rec)
    db.commit()