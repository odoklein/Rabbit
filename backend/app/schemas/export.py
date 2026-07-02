from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class ExportRequest(BaseModel):
    format: Literal["csv", "xlsx", "json"] = "csv"
    # Same filter surface as GET /api/results
    filters: dict = {}


class ExportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    format: str
    row_count: int
    status: str
    path: str | None
    created_at: datetime
