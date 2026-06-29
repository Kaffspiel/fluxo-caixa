import httpx
from datetime import date

from sqlalchemy import select, func, extract

from app.config import settings
from app.database import async_session
from app.models import Transaction, Category


async def send_whatsapp(to: str, message: str):
    url = f"{settings.EVOLUTION_API_URL}/message/sendText/{settings.WHATSAPP_INSTANCE}"
    headers = {"apikey": settings.EVOLUTION_API_KEY}
    payload = {"number": to, "text": message, "delay": 1000}
    async with httpx.AsyncClient() as client:
        await client.post(url, json=payload, headers=headers)


async def process_whatsapp_command(from_number: str, text: str) -> str:
    parts = text.strip().split()
    if not parts:
        return "Comando não reconhecido. Use:\n- #saldo\n- #receita valor descrição\n- #despesa valor descrição\n- #resumo\n- #categorias"

    cmd = parts[0].lower()

    if cmd == "#saldo":
        return await cmd_saldo()
    elif cmd == "#receita":
        return await cmd_add_transaction("receita", parts[1:], from_number)
    elif cmd == "#despesa":
        return await cmd_add_transaction("despesa", parts[1:], from_number)
    elif cmd == "#resumo":
        return await cmd_resumo()
    elif cmd == "#categorias":
        return await cmd_categorias()
    elif cmd == "#ajuda":
        return "Comandos:\n#saldo - saldo atual\n#receita R$ descrição [categoria] - add receita\n#despesa R$ descrição [categoria] - add despesa\n#resumo - resumo do mês\n#categorias - listar categorias"
    else:
        return f"Comando '{cmd}' não reconhecido. Envie #ajuda para ver os comandos."


async def cmd_saldo() -> str:
    async with async_session() as db:
        today = date.today()
        income_q = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.type == "receita",
            extract("year", Transaction.trans_date) == today.year,
            extract("month", Transaction.trans_date) == today.month,
        )
        expense_q = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.type == "despesa",
            extract("year", Transaction.trans_date) == today.year,
            extract("month", Transaction.trans_date) == today.month,
        )
        income = (await db.execute(income_q)).scalar()
        expense = (await db.execute(expense_q)).scalar()
        balance = income - expense

    return (
        f"💰 *Resumo Financeiro - {today.month:02d}/{today.year}*\n\n"
        f"📈 Receitas: R$ {income:,.2f}\n"
        f"📉 Despesas: R$ {expense:,.2f}\n"
        f"📊 Saldo: R$ {balance:,.2f}"
    )


async def cmd_add_transaction(type_: str, parts: list[str], from_number: str) -> str:
    if len(parts) < 2:
        return f"Use: #{type_} R$ descrição [categoria]"

    amount_str = parts[0].replace("R$", "").replace(".", "").replace(",", ".").strip()
    try:
        amount = float(amount_str)
    except ValueError:
        return f"Valor inválido: {parts[0]}"

    description_parts = []
    category_name = None
    for p in parts[1:]:
        if category_name is None and p.startswith("cat:"):
            category_name = p[4:]
        else:
            description_parts.append(p)
    description = " ".join(description_parts) if description_parts else type_

    async with async_session() as db:
        category_id = None
        if category_name:
            result = await db.execute(
                select(Category).where(Category.name.ilike(f"%{category_name}%"), Category.type == type_)
            )
            cat = result.scalars().first()
            if cat:
                category_id = cat.id

        person = None
        admin_numbers = [n.strip() for n in settings.WHATSAPP_ADMIN_NUMBERS.split(",") if n.strip()]
        if from_number in admin_numbers:
            if from_number == admin_numbers[0]:
                person = "Edu"
            elif len(admin_numbers) > 1 and from_number == admin_numbers[1]:
                person = "Fernanda"

        txn = Transaction(
            type=type_,
            category_id=category_id,
            description=description,
            amount=amount,
            trans_date=date.today(),
            person=person,
        )
        db.add(txn)
        await db.commit()

    emoji = "📈" if type_ == "receita" else "📉"
    return f"{emoji} {type_.title()} registrada: R$ {amount:,.2f} - {description}"


async def cmd_resumo() -> str:
    async with async_session() as db:
        today = date.today()
        income_q = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.type == "receita",
            extract("year", Transaction.trans_date) == today.year,
            extract("month", Transaction.trans_date) == today.month,
        )
        expense_q = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.type == "despesa",
            extract("year", Transaction.trans_date) == today.year,
            extract("month", Transaction.trans_date) == today.month,
        )
        income = (await db.execute(income_q)).scalar()
        expense = (await db.execute(expense_q)).scalar()

        cat_q = (
            select(Category.name, func.coalesce(func.sum(Transaction.amount), 0))
            .join(Transaction, Transaction.category_id == Category.id)
            .where(
                Transaction.type == "despesa",
                extract("year", Transaction.trans_date) == today.year,
                extract("month", Transaction.trans_date) == today.month,
            )
            .group_by(Category.name)
            .order_by(func.sum(Transaction.amount).desc())
            .limit(10)
        )
        cat_result = await db.execute(cat_q)
        top_cats = cat_result.all()

    msg = (
        f"📊 *Resumo {today.month:02d}/{today.year}*\n"
        f"━━━━━━━━━━━━━━━\n"
        f"Receitas: R$ {income:,.2f}\n"
        f"Despesas: R$ {expense:,.2f}\n"
        f"Saldo: R$ {income - expense:,.2f}\n\n"
        f"*Top Gastos:*\n"
    )
    for name, total in top_cats:
        msg += f"• {name}: R$ {total:,.2f}\n"
    return msg


async def cmd_categorias() -> str:
    async with async_session() as db:
        result = await db.execute(
            select(Category).where(Category.active == True).order_by(Category.type, Category.name)
        )
        cats = result.scalars().all()

    receitas = [c for c in cats if c.type == "receita"]
    despesas = [c for c in cats if c.type == "despesa"]

    msg = "📁 *Categorias*\n━━━━━━━━━━━━━━━\n"
    if receitas:
        msg += "\n📈 Receitas:\n"
        for c in receitas:
            msg += f"  • {c.name}\n"
    if despesas:
        msg += "\n📉 Despesas:\n"
        for c in despesas:
            msg += f"  • {c.name}\n"
    return msg
