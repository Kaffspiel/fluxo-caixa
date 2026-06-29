from datetime import datetime
from pydantic import BaseModel, ConfigDict


class CategoryBase(BaseModel):
    name: str
    type: str
    parent_id: int | None = None
    budget: float | None = 0


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: str | None = None
    type: str | None = None
    parent_id: int | None = None
    budget: float | None = None
    active: bool | None = None


class CategoryResponse(CategoryBase):
    id: int
    active: bool
    model_config = ConfigDict(from_attributes=True)
