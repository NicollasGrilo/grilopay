import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, func, select

from app.core.deps import DB, UserId
from app.models import Category, Transaction
from app.models.enums import Kind
from app.schemas.category import CategoryCreate, CategoryRead, CategoryUpdate

router = APIRouter(prefix="/categories", tags=["Categorias"])


def _get_or_404(db: Session, category_id: uuid.UUID) -> Category:
    obj = db.get(Category, category_id)
    if not obj:
        raise HTTPException(404, "Category not found")
    return obj


def _commit_or_409(db: Session):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Already exists a category with the same name and kind for this user.")


@router.get("", response_model=list[CategoryRead])
def list_categories(db: DB, user_id: UserId, kind: Kind | None = None):
    query = select(Category).where(Category.user_id == user_id)
    if kind:
        query = query.where(Category.kind == kind.value)
    return db.exec(query.order_by(Category.kind, Category.name)).all()


@router.post("", response_model=CategoryRead, status_code=201)
def create_category(data: CategoryCreate, db: DB, user_id: UserId):
    obj = Category(**data.model_dump(), user_id=user_id)
    db.add(obj)
    _commit_or_409(db)
    db.refresh(obj)
    return obj


@router.patch("/{category_id}", response_model=CategoryRead)
def update_category(category_id: uuid.UUID, data: CategoryUpdate, db: DB):
    obj = _get_or_404(db, category_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(obj, field, value)
    db.add(obj)
    _commit_or_409(db)
    db.refresh(obj)
    return obj


@router.delete("/{category_id}", status_code=204)
def delete_category(category_id: uuid.UUID, db: DB):
    obj = _get_or_404(db, category_id)
    in_use = db.exec(
        select(func.count()).select_from(Transaction).where(Transaction.category_id == category_id)
    ).one()
    if in_use:
        raise HTTPException(409, f"Category used in {in_use} transaction(s). Recategorize before deleting.")
    db.delete(obj)
    db.commit()