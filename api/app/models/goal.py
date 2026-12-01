from decimal import Decimal

from sqlalchemy import UniqueConstraint
from sqlmodel import Field

from app.models.base import Base


class Goal(Base, table=True):
    __tablename__ = "goals"
    __table_args__ = (UniqueConstraint("user_id", "year"),)

    year: int = Field(ge=2000, le=2100)
    savings_target: Decimal = Field(max_digits=12, decimal_places=2)
    emergency_reserve: Decimal = Field(max_digits=12, decimal_places=2)