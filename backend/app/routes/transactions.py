from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.database import get_db
from app.models import Transaction, Category
from app.schemas import TransactionCreate, TransactionUpdate, TransactionResponse

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("/", response_model=list[TransactionResponse])
async def list_transactions(
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    type: str | None = Query(None),
    category_id: int | None = Query(None),
    person: str | None = Query(None),
    limit: int = Query(100, le=500),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db),
):
    query = select(Transaction).options(joinedload(Transaction.category))
    conditions = []
    if start_date:
        conditions.append(Transaction.trans_date >= start_date)
    if end_date:
        conditions.append(Transaction.trans_date <= end_date)
    if type:
        conditions.append(Transaction.type == type)
    if category_id:
        conditions.append(Transaction.category_id == category_id)
    if person:
        conditions.append(Transaction.person == person)
    if conditions:
        query = query.where(and_(*conditions))
    query = query.order_by(Transaction.trans_date.desc(), Transaction.id.desc())
    query = query.limit(limit).offset(offset)
    result = await db.execute(query)
    txns = result.unique().scalars().all()
    responses = []
    for t in txns:
        resp = TransactionResponse.model_validate(t)
        resp.category_name = t.category.name if t.category else None
        responses.append(resp)
    return responses


@router.get("/summary")
async def summary(
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    conditions = []
    if start_date:
        conditions.append(Transaction.trans_date >= start_date)
    if end_date:
        conditions.append(Transaction.trans_date <= end_date)

    base_query = select(Transaction)
    if conditions:
        base_query = base_query.where(and_(*conditions))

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
        .join(Transaction, Transaction.category_id == Category.id, isouter=True)
        .where(Transaction.type == "despesa")
        .group_by(Category.name)
        .order_by(func.sum(Transaction.amount).desc())
    )
    if start_date:
        cat_q = cat_q.where(Transaction.trans_date >= start_date)
    if end_date:
        cat_q = cat_q.where(Transaction.trans_date <= end_date)
    cat_result = await db.execute(cat_q)
    categories_summary = [{"name": name, "total": round(total, 2)} for name, total in cat_result]

    return {
        "total_receitas": round(income, 2),
        "total_despesas": round(expense, 2),
        "saldo": round(income - expense, 2),
        "categorias": categories_summary,
    }


@router.post("/", response_model=TransactionResponse, status_code=201)
async def create_transaction(data: TransactionCreate, db: AsyncSession = Depends(get_db)):
    category_name = None
    if data.category_id:
        cat = await db.get(Category, data.category_id)
        if cat:
            category_name = cat.name
    txn = Transaction(**data.model_dump(by_alias=False))
    db.add(txn)
    await db.flush()
    await db.refresh(txn)
    resp = TransactionResponse.model_validate(txn)
    resp.category_name = category_name
    return resp


@router.put("/{transaction_id}", response_model=TransactionResponse)
async def update_transaction(transaction_id: int, data: TransactionUpdate, db: AsyncSession = Depends(get_db)):
    txn = await db.get(Transaction, transaction_id)
    if not txn:
        raise HTTPException(404, "Transação não encontrada")
    update_data = data.model_dump(exclude_unset=True, by_alias=False)
    for key, val in update_data.items():
        setattr(txn, key, val)
    await db.flush()
    await db.refresh(txn)
    resp = TransactionResponse.model_validate(txn)
    resp.category_name = txn.category.name if txn.category else None
    return resp


@router.delete("/{transaction_id}", status_code=204)
async def delete_transaction(transaction_id: int, db: AsyncSession = Depends(get_db)):
    txn = await db.get(Transaction, transaction_id)
    if not txn:
        raise HTTPException(404, "Transação não encontrada")
    await db.delete(txn)
