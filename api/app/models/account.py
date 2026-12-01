from sqlalchemy import String
from sqlmodel import Field

from app.models.base import Base
from app.models.enums import AccountType


class Account(Base, table=True):
    __tablename__ = "accounts"

    name: str = Field(max_length=60)
    type: AccountType = Field(sa_type=String(20))
    closing_day: int | None = Field(default=None, ge=1, le=31)
    due_day: int | None = Field(default=None, ge=1, le=31)
    active: bool = True
