from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CompanyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str | None
    website: str | None
    emails: list[str]
    phones: list[str]
    address: str | None
    city: str | None
    country: str | None
    latitude: float | None
    longitude: float | None
    rating: float | None
    reviews: int | None
    source: str
    keyword: str | None
    first_seen: datetime
    last_seen: datetime


class CompanyDetail(CompanyOut):
    place_id: str | None
    gmaps_url: str | None
    opening_hours: dict | None
    raw: dict | None
