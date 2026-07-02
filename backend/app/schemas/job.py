from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.job import JobStatus


class JobCreate(BaseModel):
    keyword: str = Field(min_length=1, max_length=255)
    location: str = Field(min_length=1, max_length=255)
    language: str = "en"
    country: str = "us"
    max_results: int = Field(default=100, ge=1, le=5000)
    proxy: str | None = None
    concurrency: int = Field(default=4, ge=1, le=64)
    timeout: int = Field(default=60, ge=5, le=600)


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    keyword: str
    location: str
    language: str
    country: str
    max_results: int
    proxy: str | None
    concurrency: int
    timeout: int
    status: JobStatus
    scrapyd_job_id: str | None
    items_scraped: int
    items_new: int
    error: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    duration_seconds: float | None
    created_by: int | None
