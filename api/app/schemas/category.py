import uuid
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from app.models.enums import BudgetGroup, Kind


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    kind: Kind
    budget_group: BudgetGroup | None = None
    monthly_limit: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)

    @model_validator(mode="after")
    def check_group(self):
        if self.kind == Kind.income:
            self.budget_group = None
        elif self.budget_group is None:
            raise ValueError("Budget group must be provided for expense categories.")
        return self


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    budget_group: BudgetGroup | None = None
    monthly_limit: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)


class CategoryRead(BaseModel):
    id: uuid.UUID
    name: str
    kind: Kind
    budget_group: BudgetGroup | None
    monthly_limit: Decimal | None