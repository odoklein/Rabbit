from datetime import datetime
from pydantic import BaseModel, ConfigDict


class JobCreate(BaseModel):
    keyword: str
    location: str
    radius: int = 5000
    max_results: int = 100


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    keyword: str
    location: str
    radius: int
    max_results: int
    status: str
    scrapyd_job_id: str | None
    created_at: datetime
    updated_at: datetime
    records_found: int
    error_message: str | None


class ResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    place_id: str
    name: str | None
    category: str | None
    address: str | None
    phone: str | None
    website: str | None
    rating: float | None
    review_count: int | None
    lat: float | None
    lng: float | None
    google_maps_url: str | None
    raw_data: dict | None
    created_at: datetime


class ResultsPage(BaseModel):
    items: list[ResultResponse]
    total: int
    page: int
    per_page: int


class StatsResponse(BaseModel):
    total_jobs: int
    total_results: int
    success_rate: float
    jobs_en_cours: int
    jobs_termine: int
    jobs_echoue: int


class SettingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    value: str
    updated_at: datetime


class SettingsUpdate(BaseModel):
    settings: dict[str, str]


class ProxyStatus(BaseModel):
    url: str
    status: str
    last_checked: datetime | None
