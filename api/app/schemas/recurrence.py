import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from app.models.enums import BusinessDayRule, Kind


class RecurrenceCreate(BaseModel):
    description: str = Field(min_length=1, max_length=120)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    kind: Kind
    day_of_month: int = Field(ge=1, le=31)
    business_day_rule: BusinessDayRule = BusinessDayRule.none
    start_date: date
    end_date: date | None = None
    category_id: uuid.UUID | None = None
    account_id: uuid.UUID | None = None
    auto_confirm: bool = False

    @model_validator(mode="after")
    def check_dates(self):
        if self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date antes de start_date")
        return self


class RecurrenceUpdate(BaseModel):
    description: str | None = Field(default=None, min_length=1, max_length=120)
    amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    end_date: date | None = None
    category_id: uuid.UUID | None = None
    auto_confirm: bool | None = None


class RecurrenceRead(BaseModel):
    id: uuid.UUID
    description: str
    amount: Decimal
    kind: Kind
    day_of_month: int
    business_day_rule: BusinessDayRule
    start_date: date
    end_date: date | None
    category_id: uuid.UUID | None
    account_id: uuid.UUID | None
    auto_confirm: bool
    active: bool
    generated_until: date | None