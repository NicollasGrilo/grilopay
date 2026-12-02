import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import Kind, Source, Status
from app.services.dates import today_br


class TransactionCreate(BaseModel):
    occurred_on: date = Field(default_factory=today_br)
    description: str = Field(min_length=1, max_length=120)
    merchant: str | None = Field(default=None, max_length=120)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    kind: Kind
    status: Status = Status.confirmed
    category_id: uuid.UUID | None = None
    account_id: uuid.UUID | None = None
    installments: int = Field(default=1, ge=1, le=48)


class TransactionUpdate(BaseModel):
    occurred_on: date | None = None
    description: str | None = Field(default=None, min_length=1, max_length=120)
    merchant: str | None = Field(default=None, max_length=120)
    amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    status: Status | None = None
    category_id: uuid.UUID | None = None
    account_id: uuid.UUID | None = None


class TransactionRead(BaseModel):
    id: uuid.UUID
    occurred_on: date
    bill_month: date
    description: str
    merchant: str | None
    amount: Decimal
    kind: Kind
    status: Status
    source: Source
    category_id: uuid.UUID | None
    account_id: uuid.UUID | None
    recurrence_id: uuid.UUID | None
    installment_group_id: uuid.UUID | None
    installment_number: int | None
    installment_total: int | None
    created_at: datetime