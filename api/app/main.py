from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlmodel import Session

from app.core.db import get_session
from app.routers import accounts, budgets, categories, cron, goals, me, recurrences, shortcut, summary, transactions

app = FastAPI(title="Finanças API")

app.include_router(accounts.router)
app.include_router(budgets.router)
app.include_router(categories.router)
app.include_router(cron.router)
app.include_router(goals.router)
app.include_router(me.router)
app.include_router(recurrences.router)
app.include_router(shortcut.router)
app.include_router(summary.router)
app.include_router(transactions.router)


@app.get("/health", tags=["Infra"])
def health(db: Session = Depends(get_session)):
    db.exec(text("select 1"))
    return {"ok": True, "db": "up"}