from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_operator
from app.database import get_db
from app.models import Company, User
from app.schemas import CompanyDetail, CompanyOut
from app.schemas.common import Page
from app.services.filters import apply_filters, apply_sort

router = APIRouter(prefix="/api/results", tags=["results"])


@router.get("", response_model=Page[CompanyOut])
def list_results(
    request: Request,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=500),
    sort: str | None = None,
    order: str = "desc",
) -> Page[CompanyOut]:
    # All remaining query params are treated as filters (see services/filters).
    filters = dict(request.query_params)
    q = apply_filters(db.query(Company), filters)
    total = q.count()
    q = apply_sort(q, sort, order)
    rows = q.offset((page - 1) * page_size).limit(page_size).all()
    return Page(
        items=rows, total=total, page=page, page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.get("/{company_id}", response_model=CompanyDetail)
def get_result(
    company_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)
) -> Company:
    c = db.get(Company, company_id)
    if c is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
    return c


@router.post("/bulk-delete", status_code=status.HTTP_200_OK)
def bulk_delete(
    ids: list[int], db: Session = Depends(get_db), _: User = Depends(require_operator)
) -> dict:
    deleted = (
        db.query(Company).filter(Company.id.in_(ids)).delete(synchronize_session=False)
    )
    db.commit()
    return {"deleted": deleted}
