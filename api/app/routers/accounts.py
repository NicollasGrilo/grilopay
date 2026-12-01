import uuid

from fastapi import APIRouter, HTTPException
from sqlmodel import Session, select

from app.core.deps import DB, UserId
from app.models import Account
from app.models.enums import AccountType
from app.schemas.account import AccountCreate, AccountRead, AccountUpdate

router = APIRouter(prefix="/accounts", tags=["Contas"])


def get_or_404(db: Session, account_id: uuid.UUID) -> Account:
    obj = db.get(Account, account_id)
    if not obj:
        raise HTTPException(404, "Account not found")
    return obj


@router.get("", response_model=list[AccountRead])
def list_accounts(db: DB, user_id: UserId, include_inactive: bool = False):
    query = select(Account).where(Account.user_id == user_id)
    if not include_inactive:
        query = query.where(Account.active == True)
    return db.exec(query.order_by(Account.name)).all()


@router.post("", response_model=AccountRead, status_code=201)
def create_account(data: AccountCreate, db: DB, user_id: UserId):
    obj = Account(**data.model_dump(), user_id=user_id)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/{account_id}", response_model=AccountRead)
def get_account(account_id: uuid.UUID, db: DB):
    return get_or_404(db, account_id)


@router.patch("/{account_id}", response_model=AccountRead)
def update_account(account_id: uuid.UUID, data: AccountUpdate, db: DB):
    obj = get_or_404(db, account_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(obj, field, value)

    if obj.type == AccountType.credit_card and (obj.closing_day is None or obj.due_day is None):
        raise HTTPException(422, "Closing day and due day must be provided for credit card accounts.")

    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{account_id}", status_code=204)
def deactivate_account(account_id: uuid.UUID, db: DB):
    obj = get_or_404(db, account_id)
    obj.active = False
    db.add(obj)
    db.commit()