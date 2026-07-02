from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class SettingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    concurrency: int
    timeout: int
    retries: int
    proxy_url: str
    proxy_rotation: bool
    google_delay: float
    playwright_headless: bool
    user_agent: str
    workers: int
    export_format: str


class SettingUpdate(BaseModel):
    concurrency: int | None = None
    timeout: int | None = None
    retries: int | None = None
    proxy_url: str | None = None
    proxy_rotation: bool | None = None
    google_delay: float | None = None
    playwright_headless: bool | None = None
    user_agent: str | None = None
    workers: int | None = None
    export_format: str | None = None
