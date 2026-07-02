from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.log import LogLevel


class LogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    level: LogLevel
    source: str
    message: str
    job_id: int | None
    created_at: datetime
