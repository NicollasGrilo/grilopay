"""rls policies and auth fk

Revision ID: cdafdc1edebb
Revises: 25e78f63c1d7
Create Date: 2026-12-01 17:25:44.964563

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision: str = 'cdafdc1edebb'
down_revision: Union[str, Sequence[str], None] = '25e78f63c1d7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLES = [
    "accounts", "card_bills", "categories", "goals",
    "monthly_budgets", "recurrences", "transactions", "user_settings"
]

def upgrade() -> None:
    for t in TABLES:
        # Enable row level security
        op.execute(f"alter table public.{t} enable row level security")

        # Create policy for authenticated users
        op.execute(f"""
            create policy "{t}_owner" on public.{t}
            for all to authenticated
            using (user_id = (select auth.uid()))
            with check (user_id = (select auth.uid()))
        """)

        # Grant permissions to authenticated role and revoke from anon
        op.execute(f"grant select, insert, update, delete on public.{t} to authenticated")
        op.execute(f"revoke all on public.{t} from anon")

        # Create foreign key constraint to users table in auth schema
        op.create_foreign_key(
            f"fk_{t}_user", t, "users", ["user_id"], ["id"],
            referent_schema="auth", ondelete="CASCADE",
        )

    # Enable row level security on alembic_version table
    op.execute("alter table public.alembic_version enable row level security")

def downgrade() -> None:
    op.execute("alter table public.alembic_version disable row level security")
    for t in reversed(TABLES):
        op.drop_constraint(f"fk_{t}_user", t, type_="foreignkey")
        op.execute(f'drop policy if exists "{t}_owner" on public.{t}')
        op.execute(f"alter table public.{t} disable row level security")
