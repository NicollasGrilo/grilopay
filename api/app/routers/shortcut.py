from datetime import timedelta
from decimal import Decimal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from app.core.deps import ShortcutDB, ShortcutUser
from app.models import Account, Category, Transaction
from app.models.base import utcnow
from app.models.enums import AccountType, Kind, Source
from app.schemas.transaction import TransactionCreate
from app.services.categorizer import guess_category_id, normalize, parse_amount
from app.services.dates import month_start, today_br
from app.services.summary import build_summary
from app.services.transactions import create_transactions

router = APIRouter(prefix="/shortcut", tags=["Atalhos"])

MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


class ShortcutIn(BaseModel):
    amount: str | float
    merchant: str = Field(min_length=1, max_length=120)
    card: str | None = Field(default=None, max_length=120)


def brl(value: Decimal) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def resolve_account(db: Session, user_id, card_name: str | None) -> Account:
    accounts = db.exec(select(Account).where(Account.user_id == user_id, Account.active == True)).all()
    cards = [a for a in accounts if a.type == AccountType.credit_card.value]

    if card_name:
        wanted = normalize(card_name)
        for acc in accounts:
            name = normalize(acc.name)
            if name in wanted or wanted in name:
                return acc
        if len(cards) == 1:
            return cards[0]
    else:
        checking = [a for a in accounts if a.type == AccountType.checking.value]
        if checking:
            return checking[0]

    raise HTTPException(422, f"I could not find the account '{card_name}'. Please check your account name or set a default account in the app settings.")


@router.post("/transactions", status_code=201)
def from_shortcut(data: ShortcutIn, db: ShortcutDB, user_id: ShortcutUser):
    try:
        amount = parse_amount(data.amount)
    except Exception:
        raise HTTPException(422, f"Invalid value: {data.amount!r}")

    merchant = data.merchant.strip()
    account = resolve_account(db, user_id, data.card)

    duplicate = db.exec(
        select(Transaction).where(
            Transaction.user_id == user_id,
            Transaction.source == Source.shortcut.value,
            Transaction.merchant == merchant,
            Transaction.amount == amount,
            Transaction.created_at >= utcnow() - timedelta(minutes=2),
        )
    ).first()
    if duplicate:
        return {"duplicate": True, "message": f"{brl(amount)} at {merchant} has already been recorded."}

    category_id = guess_category_id(db, user_id, merchant)
    tx = create_transactions(
        db, user_id,
        TransactionCreate(
            occurred_on=today_br(), description=merchant, merchant=merchant,
            amount=amount, kind=Kind.expense, category_id=category_id, account_id=account.id,
        ),
        source=Source.shortcut,
    )[0]

    category = db.get(Category, category_id) if category_id else None
    budget = build_summary(db, user_id, month_start(today_br()))["budget"]

    lines = [f"{brl(amount)} · {merchant} → {category.name if category else 'Sem categoria'}"]
    details = []
    if account.type == AccountType.credit_card.value:
        details.append(f"Fatura de {MONTHS[tx.bill_month.month - 1]}")
    if budget["per_day"] is not None:
        details.append(f"Livre hoje: {brl(budget['per_day'])}")
    if details:
        lines.append(" · ".join(details))

    return {"duplicate": False, "transaction_id": tx.id, "message": "\n".join(lines)}