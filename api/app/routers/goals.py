from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field
from sqlmodel import select

from app.core.deps import DB, UserId
from app.models import Goal

router = APIRouter(prefix="/goals", tags=["Metas"])
Year = Annotated[int, Path(ge=2000, le=2100)]


class GoalUpsert(BaseModel):
    savings_target: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    emergency_reserve: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class GoalRead(GoalUpsert):
    year: int


@router.get("/{year}", response_model=GoalRead)
def get_goal(year: Year, db: DB, user_id: UserId):
    goal = db.exec(select(Goal).where(Goal.user_id == user_id, Goal.year == year)).first()
    if not goal:
        raise HTTPException(404, "Goal not found for the specified year")
    return goal


@router.put("/{year}", response_model=GoalRead)
def upsert_goal(year: Year, data: GoalUpsert, db: DB, user_id: UserId):
    goal = db.exec(select(Goal).where(Goal.user_id == user_id, Goal.year == year)).first()
    if goal is None:
        goal = Goal(user_id=user_id, year=year, **data.model_dump())
    else:
        for field, value in data.model_dump().items():
            setattr(goal, field, value)
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal