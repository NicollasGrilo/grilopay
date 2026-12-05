import re
import unicodedata
import uuid
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func
from sqlmodel import Session, col, select

from app.models import Category, Transaction

RULES = [
    ("Transporte", ["uber", "99", "estacionamento", "posto", "shell", "ipiranga"]),
    ("Restaurante/Delivery", ["ifood", "keeta", "pizza", "esfirra", "acai", "burguer", "burger",
                              "lanche", "restaurante", "cafe", "padaria", "bar ", "pastel", "rappi"]),
    ("Lazer", ["cinema", "cinemark", "cinepolis", "ingresso", "sympla", "steam", "playstation"]),
    ("Vestuário", ["renner", "riachuelo", "c&a", "zara", "centauro", "netshoes", "roupa"]),
    ("Mercado", ["carrefour", "nagumo", "assai", "atacad", "mercado", "mercadinho", "pao de acucar"]),
    ("Saúde", ["farmacia", "drogasil", "droga raia", "totalpass", "decathlon", "academia"]),
    ("Contas", ["google", "apple.com", "netflix", "spotify", "claro", "vivo", "tim "]),
]


def normalize(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower().strip()


def category_name_for(merchant: str) -> str:
    name = normalize(merchant)
    for category, keywords in RULES:
        for kw in keywords:
            if kw == "99":
                if re.match(r"^99(\b|pop|food)", name):
                    return category
            elif kw in name:
                return category
    return "Outros"


def guess_category_id(db: Session, user_id: uuid.UUID, merchant: str) -> uuid.UUID | None:
    label = func.lower(func.coalesce(Transaction.merchant, Transaction.description))
    last = db.exec(
        select(Transaction.category_id)
        .where(
            Transaction.user_id == user_id,
            Transaction.kind == "expense",
            Transaction.category_id != None,
            label == merchant.lower().strip(),
        )
        .order_by(col(Transaction.created_at).desc())
        .limit(1)
    ).first()
    if last:
        return last

    return db.exec(
        select(Category.id).where(
            Category.user_id == user_id, Category.kind == "expense",
            Category.name == category_name_for(merchant),
        )
    ).first()


CENT = Decimal("0.01")


def parse_amount(raw: str | float | int) -> Decimal:
    if isinstance(raw, (int, float, Decimal)):
        value = Decimal(str(raw))
    else:
        s = re.sub(r"[^\d,.]", "", raw)
        if "," in s and "." in s:
            s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
        elif "," in s:
            s = s.replace(",", ".")
        elif s.count(".") == 1 and len(s.split(".")[1]) == 3:
            s = s.replace(".", "")
        if not s:
            raise ValueError("valor vazio")
        value = Decimal(s)
    value = abs(value).quantize(CENT, rounding=ROUND_HALF_UP)
    if value == 0:
        raise ValueError("valor zero")
    return value