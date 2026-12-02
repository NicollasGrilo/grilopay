import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Index, String
from sqlmodel import Field

from app.models.base import Base
from app.models.enums import Kind, Source, Status


class Transaction(Base, table=True):
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_transactions_amount_positive"),
        Index("ix_transactions_user_occurred", "user_id", "occurred_on"),
        Index("ix_transactions_user_bill", "user_id", "bill_month"),
    )

    occurred_on: date
    bill_month: date
    description: str = Field(max_length=120)
    merchant: str | None = Field(default=None, max_length=120)
    amount: Decimal = Field(max_digits=12, decimal_places=2)
    kind: Kind = Field(sa_type=String(10))
    status: Status = Field(default=Status.confirmed, sa_type=String(10))
    source: Source = Field(default=Source.manual, sa_type=String(10))

    category_id: uuid.UUID | None = Field(default=None, foreign_key="categories.id")
    account_id: uuid.UUID = Field(default=None, foreign_key="accounts.id")
    recurrence_id: uuid.UUID | None = Field(default=None, foreign_key="recurrences.id")

    installment_group_id: uuid.UUID | None = Field(default=None, index=True)
    installment_number: int | None = None
    installment_total: int | None = None