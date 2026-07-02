"""Aggregate statistics for the dashboard and statistics page."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Company, Job, JobStatus


def _series(db: Session, col, agg, days: int = 30) -> list[dict]:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    bucket = func.date_trunc("day", col).label("d")
    rows = (
        db.query(bucket, agg.label("v"))
        .filter(col >= since)
        .group_by(bucket)
        .order_by(bucket)
        .all()
    )
    return [{"date": r.d.date().isoformat(), "value": float(r.v or 0)} for r in rows]


def build_stats(db: Session) -> dict:
    now = datetime.now(timezone.utc)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)

    total_companies = db.query(func.count(Company.id)).scalar() or 0
    today_scrapes = (
        db.query(func.count(Company.id)).filter(Company.first_seen >= today).scalar() or 0
    )
    running_jobs = (
        db.query(func.count(Job.id)).filter(Job.status == JobStatus.running).scalar() or 0
    )
    failed_jobs = (
        db.query(func.count(Job.id)).filter(Job.status == JobStatus.failed).scalar() or 0
    )

    total_finished = (
        db.query(func.count(Job.id))
        .filter(Job.status.in_([JobStatus.done, JobStatus.failed]))
        .scalar()
        or 0
    )
    done_jobs = db.query(func.count(Job.id)).filter(Job.status == JobStatus.done).scalar() or 0
    success_rate = round(100.0 * done_jobs / total_finished, 1) if total_finished else 0.0

    avg_duration = (
        db.query(func.avg(Job.duration_seconds))
        .filter(Job.duration_seconds.isnot(None))
        .scalar()
        or 0.0
    )

    jobs_daily = db.query(func.count(Job.id)).filter(Job.created_at >= today).scalar() or 0
    jobs_weekly = db.query(func.count(Job.id)).filter(Job.created_at >= week_ago).scalar() or 0
    jobs_monthly = db.query(func.count(Job.id)).filter(Job.created_at >= month_ago).scalar() or 0

    proxied = db.query(func.count(Job.id)).filter(Job.proxy.isnot(None)).scalar() or 0
    total_jobs = db.query(func.count(Job.id)).scalar() or 0
    proxy_usage = round(100.0 * proxied / total_jobs, 1) if total_jobs else 0.0

    top_keywords = [
        {"keyword": r.keyword, "count": r.c}
        for r in (
            db.query(Job.keyword, func.count(Job.id).label("c"))
            .group_by(Job.keyword)
            .order_by(func.count(Job.id).desc())
            .limit(10)
            .all()
        )
    ]

    # success rate per day = done / (done+failed) per bucket
    sr_bucket = func.date_trunc("day", Job.finished_at)
    sr_rows = (
        db.query(
            sr_bucket.label("d"),
            func.sum(case((Job.status == JobStatus.done, 1), else_=0)).label("ok"),
            func.count(Job.id).label("tot"),
        )
        .filter(Job.finished_at.isnot(None))
        .group_by(sr_bucket)
        .order_by(sr_bucket)
        .all()
    )
    success_rate_per_day = [
        {"date": r.d.date().isoformat(), "value": round(100.0 * (r.ok or 0) / r.tot, 1) if r.tot else 0.0}
        for r in sr_rows
    ]

    proxy_status = "configured" if settings.proxy_url else "not set"

    return {
        "cards": {
            "total_companies": total_companies,
            "today_scrapes": today_scrapes,
            "running_jobs": running_jobs,
            "failed_jobs": failed_jobs,
            "success_rate": success_rate,
            "proxy_status": proxy_status,
        },
        "companies_per_day": _series(db, Company.first_seen, func.count(Company.id)),
        "jobs_per_day": _series(db, Job.created_at, func.count(Job.id)),
        "success_rate_per_day": success_rate_per_day,
        "response_time_per_day": _series(db, Job.finished_at, func.avg(Job.duration_seconds)),
        "jobs_daily": jobs_daily,
        "jobs_weekly": jobs_weekly,
        "jobs_monthly": jobs_monthly,
        "avg_duration_seconds": round(float(avg_duration), 1),
        "proxy_usage": proxy_usage,
        "top_keywords": top_keywords,
    }
