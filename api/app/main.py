from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlmodel import Session

from app.core.db import get_session, get_user_session
from app.core.security import current_user_id

app = FastAPI(title="Finanças API")

@app.get("/health")
def health(db: Session = Depends(get_session)):
    db.exec(text("select 1"))
    return {"ok": True, "db": "up"}

@app.get("/me")
def me(user_id: str = Depends(current_user_id)):
    return {"user_id": user_id}

@app.get("/me/db")
def me_db(db: Session = Depends(get_user_session)):
    role, uid = db.exec(text("select current_user, auth.uid()")).one()
    return {"role": role, "uid": str(uid)}