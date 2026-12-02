from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Path
from pydantic import BaseModel, Field
from sqlmodel import select

from app.core.deps import DB, UserId
from app.models import MonthlyBudget
from app.services.dates import parse_month

router = APIRouter(prefix="/budgets", tags=["Tetos mensais"])
Month = Annotated[str, Path(pattern=r"^\d{4}-\d{2}$", examples=["2027-12"])]


class BudgetUpsert(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


@router.put("/{month}")
def set_budget(month: Month, data: BudgetUpsert, db: DB, user_id: UserId):
    start = parse_month(month)
    budget = db.exec(
        select(MonthlyBudget).where(MonthlyBudget.user_id == user_id, MonthlyBudget.month == start)
    ).first() or MonthlyBudget(user_id=user_id, month=start, amount=data.amount)
    budget.amount = data.amount
    db.add(budget)
    db.commit()
    return {"month": month, "amount": budget.amount}


@router.delete("/{month}", status_code=204)
def reset_budget(month: Month, db: DB, user_id: UserId):
    budget = db.exec(
        select(MonthlyBudget).where(
            MonthlyBudget.user_id == user_id, MonthlyBudget.month == parse_month(month)
        )
    ).first()
    if budget:
        db.delete(budget)
        db.commit()