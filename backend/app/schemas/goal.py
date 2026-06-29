from datetime import date, datetime
from pydantic import BaseModel, ConfigDict


class GoalBase(BaseModel):
    name: str
    target_amount: float
    current_amount: float = 0
    deadline: date | None = None
    category: str | None = None
    notes: str | None = None


class GoalCreate(GoalBase):
    pass


class GoalUpdate(BaseModel):
    name: str | None = None
    target_amount: float | None = None
    current_amount: float | None = None
    deadline: date | None = None
    category: str | None = None
    notes: str | None = None
    active: bool | None = None


class GoalResponse(GoalBase):
    id: int
    active: bool
    progress_pct: float | None = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
