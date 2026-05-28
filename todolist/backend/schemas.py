from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ── Category ──────────────────────────────────────────────────────────────────

class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)


class CategoryResponse(BaseModel):
    id: int
    name: str

    model_config = {"from_attributes": True}


# ── Tag ───────────────────────────────────────────────────────────────────────

class TagCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)


class TagResponse(BaseModel):
    id: int
    name: str

    model_config = {"from_attributes": True}


# ── Todo ──────────────────────────────────────────────────────────────────────

class TodoCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    category_id: Optional[int] = None
    tag_names: Optional[list[str]] = None


class TodoUpdate(BaseModel):
    title: Optional[str] = None
    completed: Optional[bool] = None
    category_id: Optional[int] = None


class TodoResponse(BaseModel):
    id: int
    title: str
    completed: bool
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    tags: list[TagResponse] = []
    created_at: datetime

    model_config = {"from_attributes": True}
