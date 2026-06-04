from datetime import date
from typing import List, Optional

from pydantic import BaseModel, Field


# ── Place schemas ────────────────────────────────────────────────────────────

class PlaceCreate(BaseModel):
    external_id: int


class PlaceUpdate(BaseModel):
    notes: Optional[str] = None
    is_visited: Optional[bool] = None


class PlaceResponse(BaseModel):
    id: int
    project_id: int
    external_id: int
    title: str
    notes: Optional[str]
    is_visited: bool

    model_config = {"from_attributes": True}


# ── Project schemas ──────────────────────────────────────────────────────────

class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    start_date: Optional[date] = None
    place_ids: Optional[List[int]] = Field(default=None, max_length=10)


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    start_date: Optional[date] = None


class ProjectResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    start_date: Optional[date]
    is_completed: bool
    places: List[PlaceResponse] = []

    model_config = {"from_attributes": True}


class ProjectListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: List[ProjectResponse]
