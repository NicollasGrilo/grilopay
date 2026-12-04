import argparse
import json
import sys
import uuid
from collections import Counter
from datetime import datetime
from decimal import Decimal

import openpyxl
from sqlalchemy import create_engine, delete, func, text
from sqlalchemy.pool import NullPool
from sqlmodel import Session, select

from app.core.config import settings
from app.models import Account, Category, Transaction
from app.models.enums import AccountType, Source, Status
from app.services.billing import bill_month_for

CATEGORY_MAP = {"Alimentação": "Mercado"}
CARD_PAYMENT_METHODS = {"Cartão de Crédito"}


def read_rows(ws):
    header = [c.value for c in ws[1]]
    for line, values in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        row = dict(zip(header, values))
        if row.get("Data") is None or row.get("Valor") in (None, ""):
            continue
        yield line, row


def to_date(value):
    return value.date() if isinstance(value, datetime) else value


def to_money(value) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--card-id", required=True)
    parser.add_argument("--checking-id", required=True)
    parser.add_argument("--commit", action="store_true", help="grava de verdade")
    parser.add_argument("--replace", action="store_true", help="apaga importação anterior")
    args = parser.parse_args()

    user_id = uuid.UUID(args.user_id)
    wb = openpyxl.load_workbook(args.file, data_only=True)
    engine = create_engine(settings.database_url_direct, poolclass=NullPool)

    with Session(engine) as db:
        db.exec(text("set local role authenticated"))
        db.execute(
            text("select set_config('request.jwt.claims', :c, true)"),
            {"c": json.dumps({"sub": args.user_id, "role": "authenticated"})},
        )

        categories = {(c.name, c.kind): c.id for c in db.exec(select(Category)).all()}
        card = db.get(Account, uuid.UUID(args.card_id))
        checking = db.get(Account, uuid.UUID(args.checking_id))
        if not card or card.type != AccountType.credit_card.value:
            sys.exit("--card-id não é um cartão de crédito seu")
        if not checking:
            sys.exit("--checking-id não encontrado")

        already = db.exec(
            select(func.count()).select_from(Transaction).where(Transaction.source == Source.import_.value)
        ).one()
        if already and not args.replace:
            sys.exit(f"Já existem {already} lançamentos importados. Use --replace para refazer.")
        if args.replace:
            db.exec(delete(Transaction).where(Transaction.source == Source.import_.value))

        items, problems, totals = [], [], Counter()

        # ── Receitas ──────────────────────────────────────────────
        for line, row in read_rows(wb["Receitas"]):
            category_id = categories.get((row["Categoria"], "income"))
            if not category_id:
                problems.append(f"Receitas L{line}: categoria '{row['Categoria']}' não existe no app")
            occurred = to_date(row["Data"])
            amount = to_money(row["Valor"])
            items.append(Transaction(
                user_id=user_id, occurred_on=occurred, bill_month=bill_month_for(occurred, checking),
                description=row["Descrição"] or row["Categoria"], amount=amount,
                kind="income",
                status=(Status.planned if row["Status"] == "A Receber" else Status.confirmed).value,
                source=Source.import_.value, category_id=category_id, account_id=checking.id,
            ))
            totals["income"] += amount

        # ── Despesas ──────────────────────────────────────────────
        for line, row in read_rows(wb["Despesas"]):
            name = CATEGORY_MAP.get(row["Categoria"], row["Categoria"])
            category_id = categories.get((name, "expense"))
            if not category_id:
                problems.append(f"Despesas L{line}: categoria '{row['Categoria']}' não existe no app")

            is_card = row["Forma Pagamento"] in CARD_PAYMENT_METHODS
            account = card if is_card else checking
            occurred = to_date(row["Data"])
            bill_month = bill_month_for(occurred, account)

            sheet_bill = row.get("Fatura Mês")
            if is_card and sheet_bill and int(sheet_bill) != bill_month.month:
                problems.append(
                    f"Despesas L{line}: planilha diz fatura {int(sheet_bill)}, "
                    f"app calculou {bill_month:%m/%Y} (compra em {occurred:%d/%m/%Y})"
                )

            amount = to_money(row["Valor"])
            items.append(Transaction(
                user_id=user_id, occurred_on=occurred, bill_month=bill_month,
                description=row["Descrição"] or name, amount=amount, kind="expense",
                status=(Status.confirmed if is_card or row["Status"] == "Pago" else Status.planned).value,
                source=Source.import_.value, category_id=category_id, account_id=account.id,
            ))
            totals["expense"] += amount

        # ── Relatório ─────────────────────────────────────────────
        print(f"Lançamentos: {len(items)}")
        print(f"Receitas:  R$ {totals['income']:>12,.2f}")
        print(f"Despesas:  R$ {totals['expense']:>12,.2f}")
        if problems:
            print(f"\n⚠️  {len(problems)} aviso(s):")
            for p in problems:
                print("  -", p)

        if args.commit:
            db.add_all(items)
            db.commit()
            print("\n✅ Gravado.")
        else:
            print("\nDry run: nada foi gravado. Rode com --commit para gravar.")


if __name__ == "__main__":
    main()