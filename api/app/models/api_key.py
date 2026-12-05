from datetime import datetime

from sqlalchemy import DateTime
from sqlmodel import Field

from app.models.base import Base


class ApiKey(Base, table=True):
    __tablename__ = "api_keys"

    name: str = Field(max_length=60)
    prefix: str = Field(max_length=12)
    key_hash: str = Field(max_length=64, unique=True, index=True)
    last_used_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True), nullable=True)
    revoked_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True), nullable=True)