from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    company_id: int | None
    payload: dict
    is_new: bool
    scraped_at: datetime
