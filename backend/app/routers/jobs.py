from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Job
from app.schemas import JobCreate, JobResponse
from app.scrapyd_client import scrapyd

router = APIRouter(prefix="/api/jobs", tags=["missions"])


@router.post("", response_model=JobResponse, status_code=201)
async def create_job(payload: JobCreate, db: AsyncSession = Depends(get_db)):
    job = Job(
        keyword=payload.keyword,
        location=payload.location,
        radius=payload.radius,
        max_results=payload.max_results,
        status="en_attente",
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    scrapyd_job_id = await scrapyd.schedule_job(
        keyword=payload.keyword,
        location=payload.location,
        radius=payload.radius,
        max_results=payload.max_results,
        job_id=job.id,
    )

    if scrapyd_job_id:
        job.scrapyd_job_id = scrapyd_job_id
        job.status = "en_cours"
    else:
        job.status = "echoue"
        job.error_message = "Impossible de planifier sur Scrapyd"

    job.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(job)
    return job


@router.get("", response_model=list[JobResponse])
async def list_jobs(
    status: str | None = Query(None),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    query = select(Job).order_by(Job.created_at.desc())
    if status:
        query = query.where(Job.status == status)
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(job_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(404, "Mission introuvable")
    return job


@router.delete("/{job_id}", response_model=JobResponse)
async def cancel_job(job_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(404, "Mission introuvable")

    if job.status == "en_cours" and job.scrapyd_job_id:
        await scrapyd.cancel_job(job.scrapyd_job_id)

    job.status = "echoue"
    job.error_message = "Annulé par l'utilisateur"
    job.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(job)
    return job
