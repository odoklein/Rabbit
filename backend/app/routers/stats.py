from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Job, Result
from app.schemas import StatsResponse

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("", response_model=StatsResponse)
async def get_stats(db: AsyncSession = Depends(get_db)):
    total_jobs = (
        await db.execute(select(func.count(Job.id)))
    ).scalar() or 0

    total_results = (
        await db.execute(select(func.count(Result.id)))
    ).scalar() or 0

    jobs_termine = (
        await db.execute(
            select(func.count(Job.id)).where(Job.status == "termine")
        )
    ).scalar() or 0

    jobs_echoue = (
        await db.execute(
            select(func.count(Job.id)).where(Job.status == "echoue")
        )
    ).scalar() or 0

    jobs_en_cours = (
        await db.execute(
            select(func.count(Job.id)).where(Job.status == "en_cours")
        )
    ).scalar() or 0

    finished = jobs_termine + jobs_echoue
    success_rate = (
        round(jobs_termine / finished * 100, 1) if finished > 0 else 0.0
    )

    return StatsResponse(
        total_jobs=total_jobs,
        total_results=total_results,
        success_rate=success_rate,
        jobs_en_cours=jobs_en_cours,
        jobs_termine=jobs_termine,
        jobs_echoue=jobs_echoue,
    )
