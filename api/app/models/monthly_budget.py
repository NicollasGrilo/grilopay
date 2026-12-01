from datetime import date
from decimal import Decimal

from sqlalchemy import UniqueConstraint
from sqlmodel import Field

from app.models.base import Base


class MonthlyBudget(Base, table=True):
    __tablename__ = "monthly_budgets"
    __table_args__ = (UniqueConstraint("user_id", "month"),)

    month: date
    amount: Decimal = Field(max_digits=12, decimal_places=2)