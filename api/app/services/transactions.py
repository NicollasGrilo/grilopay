import uuid

from fastapi import HTTPException
from sqlmodel import Session

from app.models import Account, Category, Transaction
from app.models.enums import AccountType, Kind, Source
from app.schemas.transaction import TransactionCreate, TransactionUpdate
from app.services.billing import bill_month_for, split_amount
from app.services.dates import add_months


def load_account(db: Session, account_id: uuid.UUID | None) -> Account | None:
    if account_id is None:
        return None
    account = db.get(Account, account_id)
    if not account or not account.active:
        raise HTTPException(422, "Invalid or inactive account")
    return account


def check_category(db: Session, category_id: uuid.UUID | None, kind: str) -> None:
    if category_id is None:
        return
    category = db.get(Category, category_id)
    if not category:
        raise HTTPException(422, "Invalid category")
    if category.kind != kind:
        raise HTTPException(422, f"Category is of '{category.kind}', transaction is of '{kind}'")


def create_transactions(
    db: Session, user_id: uuid.UUID, data: TransactionCreate, source: Source = Source.manual
) -> list[Transaction]:
    account = load_account(db, data.account_id)
    check_category(db, data.category_id, data.kind.value)

    is_card = account is not None and account.type == AccountType.credit_card
    if data.installments > 1 and not (is_card and data.kind == Kind.expense):
        raise HTTPException(422, "Installments are only allowed for credit card expenses")

    group_id = uuid.uuid4() if data.installments > 1 else None
    items: list[Transaction] = []

    for i, amount in enumerate(split_amount(data.amount, data.installments)):
        occurred_on = add_months(data.occurred_on, i)
        items.append(
            Transaction(
                user_id=user_id,
                occurred_on=occurred_on,
                bill_month=bill_month_for(occurred_on, account),
                description=data.description,
                merchant=data.merchant,
                amount=amount,
                kind=data.kind.value,
                status=data.status.value,
                source=source.value,
                category_id=data.category_id,
                account_id=data.account_id,
                installment_group_id=group_id,
                installment_number=i + 1 if group_id else None,
                installment_total=data.installments if group_id else None,
            )
        )

    db.add_all(items)
    db.commit()
    for item in items:
        db.refresh(item)
    return items


def update_transaction(db: Session, tx: Transaction, data: TransactionUpdate) -> Transaction:
    changes = data.model_dump(exclude_unset=True)

    if "category_id" in changes:
        check_category(db, changes["category_id"], tx.kind)
    if "status" in changes and changes["status"] is not None:
        changes["status"] = changes["status"].value

    for field, value in changes.items():
        setattr(tx, field, value)

    if "occurred_on" in changes or "account_id" in changes:
        account = load_account(db, tx.account_id)
        tx.bill_month = bill_month_for(tx.occurred_on, account)

    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx