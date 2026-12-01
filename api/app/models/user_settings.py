import uuid

from sqlalchemy import String
from sqlmodel import Field, SQLModel

from app.models.enums import BudgetBasis


class UserSettings(SQLModel, table=True):
    __tablename__ = "user_settings"

    user_id: uuid.UUID = Field(primary_key=True)
    budget_basis: BudgetBasis = Field(default=BudgetBasis.purchase_date, sa_type=String(20))
    timezone: str = Field(default="America/Sao_Paulo", max_length=40)