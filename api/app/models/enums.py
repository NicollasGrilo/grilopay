from enum import Enum

class Kind(str, Enum):
    income = "income"
    expense = "expense"
    saving = "saving"


class AccountType(str, Enum):
    checking = "checking"
    credit_card = "credit_card"
    cash = "cash"
    savings = "savings"


class BudgetGroup(str, Enum):
    essential = "essential"
    lifestyle = "lifestyle"
    future = "future"


class Status(str, Enum):
    planned = "planned"
    confirmed = "confirmed"


class Source(str, Enum):
    manual = "manual"
    shortcut = "shortcut"
    recurrence = "recurrence"
    import_ = "import"


class BusinessDayRule(str, Enum):
    none = "none"
    previous = "previous"
    next = "next"


class BillStatus(str, Enum):
    open = "open"
    closed = "closed"
    paid = "paid"


class BudgetBasis(str, Enum):
    purchase_date = "purchase_date"
    bill_month = "bill_month"