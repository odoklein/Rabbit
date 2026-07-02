from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models import Log, LogLevel, User
from app.schemas import LogOut
from app.schemas.common import Page

router = APIRouter(prefix="/api/logs", tags=["logs"])


@router.get("", response_model=Page[LogOut])
def list_logs(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    level: str | None = None,
    source: str | None = None,
    job_id: int | None = None,
) -> Page[LogOut]:
    q = db.query(Log)
    if level:
        q = q.filter(Log.level == LogLevel(level))
    if source:
        q = q.filter(Log.source == source)
    if job_id is not None:
        q = q.filter(Log.job_id == job_id)
    total = q.count()
    rows = q.order_by(Log.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return Page(
        items=rows, total=total, page=page, page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )
