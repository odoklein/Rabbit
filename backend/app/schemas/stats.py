from __future__ import annotations

from pydantic import BaseModel


class OverviewCards(BaseModel):
    total_companies: int
    today_scrapes: int
    running_jobs: int
    failed_jobs: int
    success_rate: float
    proxy_status: str


class TimePoint(BaseModel):
    date: str
    value: float


class KeywordCount(BaseModel):
    keyword: str
    count: int


class StatsOut(BaseModel):
    cards: OverviewCards
    companies_per_day: list[TimePoint]
    jobs_per_day: list[TimePoint]
    success_rate_per_day: list[TimePoint]
    response_time_per_day: list[TimePoint]
    jobs_daily: int
    jobs_weekly: int
    jobs_monthly: int
    avg_duration_seconds: float
    proxy_usage: float
    top_keywords: list[KeywordCount]
