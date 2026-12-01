from decimal import Decimal

from sqlalchemy import String, UniqueConstraint
from sqlmodel import Field

from app.models.base import Base
from app.models.enums import BudgetGroup, Kind


class Category(Base, table=True):
    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("user_id", "name", "kind"),)

    name: str = Field(max_length=60)
    kind: Kind = Field(sa_type=String(10))
    budget_group: BudgetGroup | None = Field(default=None, sa_type=String(12), nullable=True)
    monthly_limit: Decimal | None = Field(default=None, max_digits=12, decimal_places=2)