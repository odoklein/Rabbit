import csv
import io
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Result
from app.schemas import ResultResponse, ResultsPage

router = APIRouter(prefix="/api/results", tags=["resultats"])


@router.get("/export")
async def export_results(
    job_id: int | None = Query(None),
    keyword: str | None = Query(None),
    location: str | None = Query(None),
    category: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    query = select(Result).order_by(Result.created_at.desc())
    query = _apply_filters(query, job_id, keyword, location, category)
    result = await db.execute(query)
    rows = result.scalars().all()

    def generate():
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "ID", "Nom", "Catégorie", "Adresse", "Téléphone",
            "Site web", "Note", "Avis", "Place ID",
            "Latitude", "Longitude", "URL Google Maps",
        ])
        yield output.getvalue()
        output.seek(0)
        output.truncate(0)

        for row in rows:
            writer.writerow([
                row.id, row.name, row.category, row.address,
                row.phone, row.website, row.rating, row.review_count,
                row.place_id, row.lat, row.lng, row.google_maps_url,
            ])
            yield output.getvalue()
            output.seek(0)
            output.truncate(0)

    return StreamingResponse(
        generate(),
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=resultats_rabbit.csv"
        },
    )


@router.get("", response_model=ResultsPage)
async def list_results(
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    job_id: int | None = Query(None),
    keyword: str | None = Query(None),
    location: str | None = Query(None),
    category: str | None = Query(None),
    search: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    base = select(Result)
    base = _apply_filters(base, job_id, keyword, location, category)

    if search:
        base = base.where(
            Result.name.ilike(f"%{search}%")
            | Result.address.ilike(f"%{search}%")
            | Result.category.ilike(f"%{search}%")
        )

    count_q = select(func.count()).select_from(base.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    query = base.order_by(Result.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    items = result.scalars().all()

    return ResultsPage(
        items=items, total=total, page=page, per_page=per_page
    )


@router.get("/{result_id}", response_model=ResultResponse)
async def get_result(result_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Result).where(Result.id == result_id)
    )
    row = result.scalar_one_or_none()
    if not row:
        raise HTTPException(404, "Résultat introuvable")
    return row


def _apply_filters(query, job_id, keyword, location, category):
    if job_id:
        query = query.where(Result.job_id == job_id)
    if keyword:
        query = query.where(Result.name.ilike(f"%{keyword}%"))
    if location:
        query = query.where(Result.address.ilike(f"%{location}%"))
    if category:
        query = query.where(Result.category.ilike(f"%{category}%"))
    return query
