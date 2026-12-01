import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import DateTime, String, UniqueConstraint
from sqlmodel import Field

from app.models.base import Base
from app.models.enums import BillStatus


class CardBill(Base, table=True):
    __tablename__ = "card_bills"
    __table_args__ = (UniqueConstraint("account_id", "month"),)

    account_id: uuid.UUID = Field(foreign_key="accounts.id")
    month:date
    closing_date: date
    due_date: date
    status: BillStatus = Field(default=BillStatus.open, sa_type=String(10))
    paid_amount: Decimal | None = Field(default=None, max_digits=12, decimal_places=2)
    paid_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True), nullable=True)