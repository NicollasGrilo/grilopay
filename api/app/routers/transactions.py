import uuid
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import delete
from sqlmodel import Session, col, select

from app.core.deps import DB, UserId
from app.models import Transaction
from app.models.enums import BudgetBasis, Kind, Status
from app.schemas.transaction import TransactionCreate, TransactionRead, TransactionUpdate
from app.services.dates import add_months, parse_month
from app.services.transactions import create_transactions, update_transaction

router = APIRouter(prefix="/transactions", tags=["Lançamentos"])


def _get_or_404(db: Session, tx_id: uuid.UUID) -> Transaction:
    tx = db.get(Transaction, tx_id)
    if not tx:
        raise HTTPException(404, "Transaction not found")
    return tx


@router.get("", response_model=list[TransactionRead])
def list_transactions(
    db: DB,
    user_id: UserId,
    month: str | None = Query(None, pattern=r"^\d{4}-\d{2}$", examples=["2027-01"]),
    basis: BudgetBasis = BudgetBasis.purchase_date,
    kind: Kind | None = None,
    status: Status | None = None,
    category_id: uuid.UUID | None = None,
    account_id: uuid.UUID | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    query = select(Transaction).where(Transaction.user_id == user_id)

    if month:
        start = parse_month(month)
        date_col = Transaction.occurred_on if basis == BudgetBasis.purchase_date else Transaction.bill_month
        query = query.where(date_col >= start, date_col < add_months(start, 1))
    if kind:
        query = query.where(Transaction.kind == kind.value)
    if status:
        query = query.where(Transaction.status == status.value)
    if category_id:
        query = query.where(Transaction.category_id == category_id)
    if account_id:
        query = query.where(Transaction.account_id == account_id)

    query = query.order_by(col(Transaction.occurred_on).desc(), col(Transaction.created_at).desc())
    return db.exec(query.offset(offset).limit(limit)).all()


@router.post("", response_model=list[TransactionRead], status_code=201)
def create(data: TransactionCreate, db: DB, user_id: UserId):
    return create_transactions(db, user_id, data)


@router.get("/{tx_id}", response_model=TransactionRead)
def get_one(tx_id: uuid.UUID, db: DB):
    return _get_or_404(db, tx_id)


@router.patch("/{tx_id}", response_model=TransactionRead)
def update(tx_id: uuid.UUID, data: TransactionUpdate, db: DB):
    return update_transaction(db, _get_or_404(db, tx_id), data)


@router.post("/{tx_id}/confirm", response_model=TransactionRead)
def confirm(tx_id: uuid.UUID, db: DB):
    tx = _get_or_404(db, tx_id)
    tx.status = Status.confirmed.value
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


@router.delete("/{tx_id}", status_code=204)
def remove(tx_id: uuid.UUID, db: DB, scope: Literal["single", "group"] = "single"):
    tx = _get_or_404(db, tx_id)
    if scope == "group" and tx.installment_group_id:
        db.exec(delete(Transaction).where(Transaction.installment_group_id == tx.installment_group_id))
    else:
        db.delete(tx)
    db.commit()