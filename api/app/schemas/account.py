import uuid

from pydantic import BaseModel, Field, model_validator

from app.models.enums import AccountType


class AccountCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    type: AccountType
    closing_day: int | None = Field(default=None, ge=1, le=31)
    due_day: int | None = Field(default=None, ge=1, le=31)

    @model_validator(mode="after")
    def check_card_days(self):
        if self.type == AccountType.credit_card:
            if self.closing_day is None or self.due_day is None:
                raise ValueError("Closing day and due day must be provided for credit card accounts.")
        else:
            self.closing_day = self.due_day = None
        return self


class AccountUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    closing_day: int | None = Field(default=None, ge=1, le=31)
    due_day: int | None = Field(default=None, ge=1, le=31)
    active: bool | None = None


class AccountRead(BaseModel):
    id: uuid.UUID
    name: str
    type: AccountType
    closing_day: int | None
    due_day: int | None
    active: bool