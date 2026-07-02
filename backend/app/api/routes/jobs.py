from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_operator
from app.core.logging import db_log
from app.database import get_db
from app.models import Job, JobStatus, Location, User
from app.schemas import JobCreate, JobOut
from app.schemas.common import Page
from app.services import scrapyd_client

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def _schedule(db: Session, job: Job) -> None:
    """Submit a job to Scrapyd and mark it running (or failed)."""
    try:
        job.scrapyd_job_id = scrapyd_client.schedule(job)
        job.status = JobStatus.running
        job.started_at = datetime.now(timezone.utc)
        job.error = None
        db.commit()
        db_log(db, "info", "backend", f"Scheduled job {job.id} ({job.keyword})", job.id)
    except scrapyd_client.ScrapydError as e:
        job.status = JobStatus.failed
        job.error = str(e)
        db.commit()
        db_log(db, "error", "backend", f"Failed to schedule job {job.id}: {e}", job.id)
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Scrapyd error: {e}")


@router.get("", response_model=Page[JobOut])
def list_jobs(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=200),
    status_filter: str | None = Query(None, alias="status"),
) -> Page[JobOut]:
    q = db.query(Job)
    if status_filter:
        q = q.filter(Job.status == JobStatus(status_filter))
    total = q.count()
    rows = q.order_by(Job.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return Page(
        items=rows, total=total, page=page, page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job(
    body: JobCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_operator),
) -> Job:
    job = Job(**body.model_dump(), status=JobStatus.queued, created_by=user.id)
    db.add(job)
    db.commit()
    db.refresh(job)

    # Track location usage for stats / "most searched"
    loc = (
        db.query(Location)
        .filter(Location.city == body.location, Location.country == body.country)
        .one_or_none()
    )
    if loc is None:
        db.add(Location(city=body.location, country=body.country, count=1))
    else:
        loc.count += 1
    db.commit()

    _schedule(db, job)
    db.refresh(job)
    return job


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    return job


@router.post("/{job_id}/start", response_model=JobOut)
def start_job(job_id: int, db: Session = Depends(get_db), _: User = Depends(require_operator)) -> Job:
    job = _require(db, job_id)
    if job.status in (JobStatus.running,):
        raise HTTPException(status.HTTP_409_CONFLICT, "Job already running")
    _schedule(db, job)
    db.refresh(job)
    return job


@router.post("/{job_id}/cancel", response_model=JobOut)
def cancel_job(job_id: int, db: Session = Depends(get_db), _: User = Depends(require_operator)) -> Job:
    job = _require(db, job_id)
    if job.scrapyd_job_id:
        try:
            scrapyd_client.cancel(job.scrapyd_job_id)
        except scrapyd_client.ScrapydError:
            pass
    job.status = JobStatus.cancelled
    job.finished_at = datetime.now(timezone.utc)
    db.commit()
    db_log(db, "warning", "backend", f"Cancelled job {job.id}", job.id)
    db.refresh(job)
    return job


@router.post("/{job_id}/pause", response_model=JobOut)
def pause_job(job_id: int, db: Session = Depends(get_db), _: User = Depends(require_operator)) -> Job:
    # Scrapyd has no native pause; we stop the run and mark it paused so it can
    # be resumed (re-scheduled) later.
    job = _require(db, job_id)
    if job.scrapyd_job_id:
        try:
            scrapyd_client.cancel(job.scrapyd_job_id)
        except scrapyd_client.ScrapydError:
            pass
    job.status = JobStatus.paused
    db.commit()
    db.refresh(job)
    return job


@router.post("/{job_id}/resume", response_model=JobOut)
def resume_job(job_id: int, db: Session = Depends(get_db), _: User = Depends(require_operator)) -> Job:
    job = _require(db, job_id)
    if job.status != JobStatus.paused:
        raise HTTPException(status.HTTP_409_CONFLICT, "Job is not paused")
    _schedule(db, job)
    db.refresh(job)
    return job


@router.post("/{job_id}/duplicate", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def duplicate_job(
    job_id: int, db: Session = Depends(get_db), user: User = Depends(require_operator)
) -> Job:
    src = _require(db, job_id)
    clone = Job(
        keyword=src.keyword, location=src.location, language=src.language,
        country=src.country, max_results=src.max_results, proxy=src.proxy,
        concurrency=src.concurrency, timeout=src.timeout,
        status=JobStatus.queued, created_by=user.id,
    )
    db.add(clone)
    db.commit()
    db.refresh(clone)
    _schedule(db, clone)
    db.refresh(clone)
    return clone


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(job_id: int, db: Session = Depends(get_db), _: User = Depends(require_operator)):
    job = _require(db, job_id)
    if job.scrapyd_job_id and job.status == JobStatus.running:
        try:
            scrapyd_client.cancel(job.scrapyd_job_id)
        except scrapyd_client.ScrapydError:
            pass
    db.delete(job)
    db.commit()


def _require(db: Session, job_id: int) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    return job
