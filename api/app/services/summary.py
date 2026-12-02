import calendar
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import and_, func
from sqlmodel import Session, select

from api.app.models import goal
from app.models import Account, Category, Goal, MonthlyBudget, Transaction, UserSettings
from app.models.enums import AccountType, BudgetBasis
from app.services.dates import add_months, today_br

CENT = Decimal("0.01")
T = Transaction


def month_progress(month: date, today: date) -> tuple[int, Decimal]:
    """(days, including today; % of the month already elapsed)."""
    days_in_month = calendar.monthrange(month.year, month.month)[1]
    if (today.year, today.month) == (month.year, month.month):
        return days_in_month - today.day + 1, Decimal(today.day) / days_in_month
    if today < month:
        return days_in_month, Decimal(0)
    return 0, Decimal(1)


def _pct(part: Decimal, whole: Decimal | None) -> Decimal | None:
    if whole is None or whole <= 0:
        return None
    return (part / whole * 100).quantize(Decimal("0.1"))


def _sum(db: Session, *conditions) -> Decimal:
    value = db.exec(select(func.coalesce(func.sum(T.amount), 0)).where(*conditions)).one()
    return Decimal(value)


def build_summary(db: Session, user_id: uuid.UUID, month: date) -> dict:
    today = today_br()
    settings = db.get(UserSettings, user_id)
    basis = settings.budget_basis if settings else BudgetBasis.purchase_date.value

    # Use the correct date column based on the budget basis
    date_col = T.occurred_on if basis == BudgetBasis.purchase_date.value else T.bill_month

    mine = T.user_id == user_id
    next_month = add_months(month, 1)
    year_start, year_end = date(month.year, 1, 1), date(month.year + 1, 1, 1)
    expense_in_month = and_(T.kind == "expense", date_col >= month, date_col < next_month)

    # ── Year ────────────────────────────────────────────────────────────
    income_year = _sum(db, mine, T.kind == "income", T.occurred_on >= year_start, T.occurred_on < year_end)
    expense_year = _sum(db, mine, T.kind == "expense", date_col >= year_start, date_col < year_end)
    saved_year = _sum(db, mine, T.kind == "saving", T.status == "confirmed",
                      T.occurred_on >= year_start, T.occurred_on < year_end)

    goal = db.exec(select(Goal).where(Goal.user_id == user_id, Goal.year == month.year)).first()
    reserved = (goal.savings_target + goal.emergency_reserve) if goal else None

    # ── Monthly Cap ────────────────────────────────────────────────────
    default_cap = ((income_year - reserved) / 12).quantize(CENT) if reserved is not None else None
    override = db.exec(
        select(MonthlyBudget).where(MonthlyBudget.user_id == user_id, MonthlyBudget.month == month)
    ).first()
    cap = override.amount if override else default_cap

    # ── Month ────────────────────────────────────────────────────────────
    income_month = _sum(db, mine, T.kind == "income", T.occurred_on >= month, T.occurred_on < next_month)
    spent = _sum(db, mine, expense_in_month, T.status == "confirmed")
    planned = _sum(db, mine, expense_in_month, T.status == "planned")

    free = (cap - spent - planned) if cap is not None else None
    days_left, elapsed = month_progress(month, today)
    per_day = (
        (max(free, Decimal(0)) / days_left).quantize(CENT)
        if free is not None and days_left
        else None
    )
    spent_pct = _pct(spent, cap)
    elapsed_pct = (elapsed * 100).quantize(Decimal("0.1"))

    # ── 50/30/20 ────────────────────────────────
    rows = db.exec(
        select(Category.budget_group, func.sum(T.amount))
        .join(Category, T.category_id == Category.id, isouter=True)
        .where(mine, expense_in_month)
        .group_by(Category.budget_group)
    ).all()
    by_group = {
        (group or "uncategorized"): {"amount": Decimal(total), "pct_of_income": _pct(Decimal(total), income_month)}
        for group, total in rows
    }

    # ── Monthly invoices (always by bill_month) ─────────────────────────
    cards = db.exec(
        select(Account).where(
            Account.user_id == user_id, Account.type == AccountType.credit_card.value, Account.active == True  # noqa: E712
        )
    ).all()
    bills = [
        {
            "account_id": card.id,
            "name": card.name,
            "due_date": date(month.year, month.month, min(card.due_day, calendar.monthrange(month.year, month.month)[1])),
            "amount": _sum(db, mine, T.kind == "expense", T.account_id == card.id, T.bill_month == month),
        }
        for card in cards
    ]

    # ── Goal ───────────────────────────────────────────────────────────
    months_left_in_year = 12 - month.month + 1
    remaining_goal = max(reserved - saved_year, Decimal(0)) if reserved is not None else None

    warnings = []
    if goal is None:
        warnings.append("no_goal")
    elif default_cap is not None and default_cap <= 0:
        warnings.append("income_below_goal")
    if free is not None and free < 0:
        warnings.append("over_budget")

    return {
        "month": month.strftime("%Y-%m"),
        "basis": basis,
        "warnings": warnings,
        "budget": {
            "cap": cap,
            "cap_is_custom": override is not None,
            "spent": spent,
            "planned": planned,
            "free": free,
            "per_day": per_day,
            "days_left": days_left,
            "spent_pct": spent_pct,
            "month_elapsed_pct": elapsed_pct,
            "ahead_of_pace": spent_pct is not None and spent_pct > elapsed_pct,
        },
        "income_month": income_month,
        "by_group": by_group,
        "card_bills": bills,
        "year": {
            "income": income_year,
            "expenses": expense_year,
            "reserved": reserved,
            "available": (income_year - reserved - expense_year) if reserved is not None else None,
        },
        "goal": {
            "target": reserved,
            "saved": saved_year,
            "progress_pct": _pct(saved_year, reserved),
            "needed_per_month": (remaining_goal / months_left_in_year).quantize(CENT)
            if remaining_goal is not None
            else None,
        },
    }