import hashlib
import secrets

from fastapi import Header, HTTPException, status
from sqlmodel import Session, select

from app.core.db import engine
from app.models import ApiKey
from app.models.base import utcnow

KEY_PREFIX = "gp_"


def generate_key() -> tuple[str, str, str]:
    key = KEY_PREFIX + secrets.token_urlsafe(32)
    return key, key[:10], hash_key(key)


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def api_key_user_id(x_api_key: str = Header(..., alias="x-api-key")) -> str:
    with Session(engine) as db:
        key = db.exec(
            select(ApiKey).where(ApiKey.key_hash == hash_key(x_api_key), ApiKey.revoked_at == None)
        ).first()
        if not key:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or revoked API key")
        key.last_used_at = utcnow()
        db.add(key)
        db.commit()
        return str(key.user_id)