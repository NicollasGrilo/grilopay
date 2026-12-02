from datetime import date
from decimal import ROUND_DOWN, Decimal

from app.models.enums import AccountType
from app.services.dates import add_months, clamp_day, month_start

CENT = Decimal("0.01")


def card_bill_month(purchase: date, closing_day: int, due_day: int) -> date:
    closing_this_month = clamp_day(purchase.year, purchase.month, closing_day)

    closing_month = month_start(purchase)
    if purchase.day >= closing_this_month:
        closing_month = add_months(closing_month, 1)

    if due_day > closing_day:
        return closing_month
    return add_months(closing_month, 1)


def bill_month_for(occurred_on: date, account) -> date:
    if account is not None and account.type == AccountType.credit_card:
        return card_bill_month(occurred_on, account.closing_day, account.due_day)
    return month_start(occurred_on)


def split_amount(total: Decimal, installments: int) -> list[Decimal]:
    base = (total / installments).quantize(CENT, rounding=ROUND_DOWN)
    return [base] * (installments - 1) + [total - base * (installments - 1)]