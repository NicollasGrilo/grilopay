"""rename ocurred_on to occurred_on

Revision ID: e8073947f52b
Revises: 5d2f491aab3c
Create Date: 2026-12-02 19:43:43.073880

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision: str = 'e8073947f52b'
down_revision: Union[str, Sequence[str], None] = '5d2f491aab3c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column("transactions", "ocurred_on", new_column_name="occurred_on")


def downgrade() -> None:
    op.alter_column("transactions", "occurred_on", new_column_name="ocurred_on")
