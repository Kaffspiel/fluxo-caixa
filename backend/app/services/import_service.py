from io import BytesIO
from datetime import datetime, timedelta

import openpyxl
from sqlalchemy import select

from app.database import async_session
from app.models import Category, Transaction


async def import_from_xlsx(content: bytes) -> int:
    wb = openpyxl.load_workbook(BytesIO(content), data_only=True)
    count = 0

    async with async_session() as db:
        for sheet_name in wb.sheetnames:
            if sheet_name in ("RESUMO", "GASTOS CRÉDITO"):
                continue
            ws = wb[sheet_name]

            dates = []
            for col in range(2, ws.max_column + 1):
                cell = ws.cell(row=3, column=col)
                if isinstance(cell.value, (int, float)):
                    excel_epoch = datetime(1899, 12, 30)
                    dt = excel_epoch + timedelta(days=cell.value)
                    dates.append(dt.date())
                else:
                    dates.append(cell.value)

            categories_cache = {}

            async def get_category_id(name: str, type_: str) -> int | None:
                if not name:
                    return None
                key = (name, type_)
                if key in categories_cache:
                    return categories_cache[key]
                result = await db.execute(
                    select(Category).where(Category.name == name, Category.type == type_)
                )
                cat = result.scalar_one_or_none()
                if cat:
                    categories_cache[key] = cat.id
                    return cat.id
                cat = Category(name=name, type=type_)
                db.add(cat)
                await db.flush()
                categories_cache[key] = cat.id
                return cat.id

            for row_idx in range(4, ws.max_row + 1):
                label = ws.cell(row=row_idx, column=1).value
                if not label or label in ("", "Dia"):
                    continue

                type_ = None
                if row_idx <= 7:
                    continue
                if 10 <= row_idx <= 25:
                    type_ = "receita"
                elif row_idx >= 27:
                    if label in ("Despesas", "Desp. Fixas", "Investimentos", "Variáveis"):
                        continue
                    type_ = "despesa"

                if not type_:
                    continue

                for col_idx, dt in enumerate(dates, start=2):
                    val = ws.cell(row=row_idx, column=col_idx).value
                    if val is None or val == 0:
                        continue
                    if col_idx > ws.max_column:
                        break

                    category_id = await get_category_id(label, type_)
                    txn = Transaction(
                        type=type_,
                        category_id=category_id,
                        description=f"{label} - {sheet_name}",
                        amount=float(val),
                        trans_date=dt,
                    )
                    db.add(txn)
                    count += 1

        await db.commit()
    return count
