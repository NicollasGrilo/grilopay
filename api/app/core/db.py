import json

from fastapi import Depends
from sqlalchemy import event, text
from sqlalchemy.pool import NullPool
from sqlmodel import Session, create_engine

from app.core.config import settings
from app.core.security import current_user_id

engine = create_engine(
    settings.database_url,
    poolclass=NullPool,
    connect_args={"prepare_threshold": None},
)


def get_session():
    with Session(engine) as session:
        yield session


def apply_rls(session: Session, user_id: str) -> None:
    claims = json.dumps({"sub": str(user_id), "role": "authenticated"})
    
    @event.listens_for(session, "after_begin")
    def _apply(session, transaction, connection):
        connection.execute(text("set local role authenticated"))
        connection.execute(
            text("select set_config('request.jwt.claims', :claims, true)"),
            {"claims": claims},
        )


def get_user_session(user_id: str = Depends(current_user_id)):
    with Session(engine) as session:
        apply_rls(session, user_id)
        yield session