from datetime import date, datetime

from fastapi import APIRouter, Depends, Query, HTTPException, UploadFile, File
from sqlalchemy import select, func, and_, extract
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db, async_session
from app.models import Transaction, Category
from app.services.import_service import import_from_xlsx

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/monthly/{year}/{month}")
async def monthly_report(year: int, month: int, db: AsyncSession = Depends(get_db)):
    conditions = [
        extract("year", Transaction.trans_date) == year,
        extract("month", Transaction.trans_date) == month,
    ]

    income_q = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
        Transaction.type == "receita", *conditions
    )
    expense_q = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
        Transaction.type == "despesa", *conditions
    )

    income = (await db.execute(income_q)).scalar()
    expense = (await db.execute(expense_q)).scalar()

    cat_q = (
        select(Category.name, func.coalesce(func.sum(Transaction.amount), 0))
        .join(Transaction, Transaction.category_id == Category.id)
        .where(Transaction.type == "despesa", Transaction.trans_date >= date(year, month, 1))
        .group_by(Category.name)
        .order_by(func.sum(Transaction.amount).desc())
    )
    if month == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month + 1, 1)
    cat_q = cat_q.where(Transaction.trans_date < end)
    cat_result = await db.execute(cat_q)

    person_q = (
        select(Transaction.person, func.coalesce(func.sum(Transaction.amount), 0))
        .where(Transaction.person.isnot(None), Transaction.person != "", *conditions)
        .group_by(Transaction.person)
    )
    person_result = await db.execute(person_q)

    return {
        "mes": f"{month:02d}/{year}",
        "total_receitas": round(income, 2),
        "total_despesas": round(expense, 2),
        "saldo": round(income - expense, 2),
        "categorias": [{"name": name, "total": round(total, 2)} for name, total in cat_result],
        "por_pessoa": [{"pessoa": p, "total": round(t, 2)} for p, t in person_result],
    }


@router.get("/balance")
async def balance_history(
    months: int = Query(6, le=24),
    db: AsyncSession = Depends(get_db),
):
    today = date.today()
    results = []
    for i in range(months - 1, -1, -1):
        m = today.month - i
        y = today.year
        while m < 1:
            m += 12
            y -= 1
        income_q = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.type == "receita",
            extract("year", Transaction.trans_date) == y,
            extract("month", Transaction.trans_date) == m,
        )
        expense_q = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.type == "despesa",
            extract("year", Transaction.trans_date) == y,
            extract("month", Transaction.trans_date) == m,
        )
        income = (await db.execute(income_q)).scalar()
        expense = (await db.execute(expense_q)).scalar()
        results.append({
            "mes": f"{m:02d}/{y}",
            "receitas": round(income, 2),
            "despesas": round(expense, 2),
            "saldo": round(income - expense, 2),
        })
    return results


@router.post("/import-xlsx")
async def import_xlsx(file: UploadFile = File(...)):
    if not file.filename.endswith(".xlsx"):
        raise HTTPException(400, "Formato inválido. Envie um arquivo .xlsx")
    content = await file.read()
    result = await import_from_xlsx(content)
    return {"message": "Importação concluída", "transacoes_criadas": result}
