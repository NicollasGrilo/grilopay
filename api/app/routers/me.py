import uuid
from datetime import datetime
from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlmodel import select

from app.core.api_keys import generate_key
from app.core.deps import DB, UserId
from app.models import Category, UserSettings, ApiKey
from app.models.base import utcnow
from app.models.enums import BudgetGroup as G
from app.models.enums import Kind as K
from app.models.enums import BudgetBasis

router = APIRouter(prefix="/me", tags=["Usuário"])

DEFAULT_CATEGORIES = [
    ("Salário", K.income, None),
    ("Contas", K.expense, G.essential),
    ("Mercado", K.expense, G.essential),
    ("Saúde", K.expense, G.essential),
    ("Transporte", K.expense, G.essential),
    ("Restaurante/Delivery", K.expense, G.lifestyle),
    ("Lazer", K.expense, G.lifestyle),
    ("Vestuário", K.expense, G.lifestyle),
    ("Outros", K.expense, G.lifestyle),
    ("Reserva de emergência", K.saving, G.future),
    ("Investimentos", K.saving, G.future),
]


class ApiKeyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)


class SettingsUpdate(BaseModel):
    budget_basis: BudgetBasis


@router.get("")
def me(user_id: UserId):
    return {"user_id": user_id}


@router.post("/bootstrap")
def bootstrap(db: DB, user_id: UserId):
    if not db.get(UserSettings, user_id):
        db.add(UserSettings(user_id=user_id))

    existing = {
        (name, kind)
        for name, kind in db.exec(
            select(Category.name, Category.kind).where(Category.user_id == user_id)
        ).all()
    }

    created = 0
    for name, kind, group in DEFAULT_CATEGORIES:
        if (name, kind.value) not in existing:
            db.add(Category(user_id=user_id, name=name, kind=kind.value,
                            budget_group=group.value if group else None))
            created += 1

    db.commit()
    return {"categories_created": created}


def _get_settings(db, user_id) -> UserSettings:
    settings = db.get(UserSettings, user_id)
    if settings is None:
        settings = UserSettings(user_id=user_id)
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


@router.get("/settings")
def get_settings(db: DB, user_id: UserId):
    return _get_settings(db, user_id)


@router.patch("/settings")
def update_settings(data: SettingsUpdate, db: DB, user_id: UserId):
    settings = _get_settings(db, user_id)
    settings.budget_basis = data.budget_basis.value
    db.add(settings)
    db.commit()
    db.refresh(settings)
    return settings


@router.post("/api-keys", status_code=201)
def create_api_key(data: ApiKeyCreate, db: DB, user_id: UserId):
    key, prefix, key_hash = generate_key()
    db.add(ApiKey(user_id=user_id, name=data.name, prefix=prefix, key_hash=key_hash))
    db.commit()
    return {"key": key, "warning": "Save this now: this key will not be shown again."}


@router.get("/api-keys")
def list_api_keys(db: DB, user_id: UserId):
    keys = db.exec(select(ApiKey).where(ApiKey.user_id == user_id)).all()
    return [
        {"id": k.id, "name": k.name, "prefix": k.prefix, "last_used_at": k.last_used_at,
         "revoked": k.revoked_at is not None}
        for k in keys
    ]


@router.delete("/api-keys/{key_id}", status_code=204)
def revoke_api_key(key_id: uuid.UUID, db: DB):
    key = db.get(ApiKey, key_id)
    if key and key.revoked_at is None:
        key.revoked_at = utcnow()
        db.add(key)
        db.commit()