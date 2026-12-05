from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler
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


@app.exception_handler(HTTPException)
async def shortcut_http_error(request: Request, exc: HTTPException):
    if request.url.path.startswith("/shortcut"):
        return JSONResponse({"message": f"⚠️ {exc.detail}"}, status_code=exc.status_code)
    return await http_exception_handler(request, exc)


@app.exception_handler(RequestValidationError)
async def shortcut_validation_error(request: Request, exc: RequestValidationError):
    if request.url.path.startswith("/shortcut"):
        fields = ", ".join(str(e["loc"][-1]) for e in exc.errors())
        return JSONResponse({"message": f"⚠️ Dados inválidos do Atalho: {fields}"}, status_code=422)
    return await request_validation_exception_handler(request, exc)