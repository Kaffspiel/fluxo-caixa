from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class TransactionBase(BaseModel):
    type: str
    category_id: Optional[int] = None
    description: Optional[str] = None
    amount: float
    trans_date: date
    payment_method: Optional[str] = None
    recurrent: bool = False
    recurrent_id: Optional[str] = None
    notes: Optional[str] = None
    person: Optional[str] = None


class TransactionCreate(TransactionBase):
    pass


class TransactionUpdate(BaseModel):
    type: Optional[str] = None
    category_id: Optional[int] = None
    description: Optional[str] = None
    amount: Optional[float] = None
    trans_date: Optional[date] = None
    payment_method: Optional[str] = None
    recurrent: Optional[bool] = None
    recurrent_id: Optional[str] = None
    notes: Optional[str] = None
    person: Optional[str] = None


class TransactionResponse(TransactionBase):
    id: int
    created_at: datetime
    updated_at: datetime
    category_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
