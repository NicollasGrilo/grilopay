import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, String
from sqlmodel import Field

from app.models.base import Base
from app.models.enums import BusinessDayRule, Kind


class Recurrence(Base, table=True):
    __tablename__ = "recurrences"
    __table_args__ = (CheckConstraint("amount > 0", name="ck_recurrences_amount_positive"),)

    generated_until: date | None = None
    auto_confirm: bool = False
    description: str = Field(max_length=120)
    amount: Decimal = Field(max_digits=12, decimal_places=2)
    kind: Kind = Field(sa_type=String(10))
    day_of_month: int = Field(ge=1, le=31)
    business_day_rule: BusinessDayRule = Field(default=BusinessDayRule.none, sa_type=String(10))
    start_date: date
    end_date: date | None = None
    active: bool = True


    category_id: uuid.UUID | None = Field(default=None, foreign_key="categories.id")
    account_id: uuid.UUID = Field(default=None, foreign_key="accounts.id")