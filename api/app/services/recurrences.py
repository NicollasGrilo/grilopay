from datetime import date, timedelta

import holidays
from sqlmodel import Session

from app.models import Account, Recurrence, Transaction
from app.models.enums import BusinessDayRule, Source, Status
from app.services.billing import bill_month_for
from app.services.dates import add_months, clamp_day, month_start


def is_business_day(d: date) -> bool:
    return d.weekday() < 5 and d not in holidays.Brazil(years=d.year)


def occurrence_date(day_of_month: int, rule: str, month: date) -> date:
    d = date(month.year, month.month, clamp_day(month.year, month.month, day_of_month))
    if rule == BusinessDayRule.none.value:
        return d
    step = timedelta(days=-1 if rule == BusinessDayRule.previous.value else 1)
    while not is_business_day(d):
        d += step
    return d


def horizon(today: date) -> date:
    return date(today.year + (1 if today.month == 12 else 0), 12, 1)


def pending_months(rec: Recurrence, until: date) -> list[date]:
    start = month_start(rec.start_date)
    if rec.generated_until:
        start = max(start, add_months(rec.generated_until, 1))
    end = month_start(until)
    if rec.end_date:
        end = min(end, month_start(rec.end_date))

    months, m = [], start
    while m <= end:
        months.append(m)
        m = add_months(m, 1)
    return months


def generate(db: Session, rec: Recurrence, until: date) -> int:
    if not rec.active:
        return 0
    account = db.get(Account, rec.account_id) if rec.account_id else None
    created = 0

    for month in pending_months(rec, until):
        occurred = occurrence_date(rec.day_of_month, rec.business_day_rule, month)
        if occurred >= rec.start_date:
            db.add(Transaction(
                user_id=rec.user_id,
                occurred_on=occurred,
                bill_month=bill_month_for(occurred, account),
                description=rec.description,
                amount=rec.amount,
                kind=rec.kind,
                status=Status.planned.value,
                source=Source.recurrence.value,
                category_id=rec.category_id,
                account_id=rec.account_id,
                recurrence_id=rec.id,
            ))
            created += 1
        rec.generated_until = month

    db.add(rec)
    return created