import uuid
from typing import Annotated

from fastapi import Depends
from sqlmodel import Session

from app.core.db import get_user_session, apply_rls, engine
from app.core.api_keys import api_key_user_id
from app.core.security import current_user_id

def _user_uuid(user_id: str = Depends(current_user_id)) -> uuid.UUID:
    return uuid.UUID(user_id)


def get_shortcut_session(user_id: str = Depends(api_key_user_id)):
    with Session(engine) as session:
        apply_rls(session, user_id)
        yield session


def _api_user_uuid(user_id: str = Depends(api_key_user_id)) -> uuid.UUID:
    return uuid.UUID(user_id)


DB = Annotated[Session, Depends(get_user_session)]
UserId = Annotated[uuid.UUID, Depends(_user_uuid)]
ShortcutDB = Annotated[Session, Depends(get_shortcut_session)]
ShortcutUser = Annotated[uuid.UUID, Depends(_api_user_uuid)]