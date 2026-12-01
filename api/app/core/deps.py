import uuid
from typing import Annotated

from fastapi import Depends
from sqlmodel import Session

from app.core.db import get_user_session
from app.core.security import current_user_id

def _user_uuid(user_id: str = Depends(current_user_id)) -> uuid.UUID:
    return uuid.UUID(user_id)


DB = Annotated[Session, Depends(get_user_session)]
UserId = Annotated[uuid.UUID, Depends(_user_uuid)]