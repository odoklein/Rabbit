from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models import Company, Result, User
from app.schemas import CompanyDetail, ResultOut

router = APIRouter(prefix="/api/companies", tags=["companies"])


@router.get("/{company_id}", response_model=CompanyDetail)
def get_company(
    company_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)
) -> Company:
    c = db.get(Company, company_id)
    if c is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Company not found")
    return c


@router.get("/{company_id}/history", response_model=list[ResultOut])
def company_history(
    company_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)
) -> list[Result]:
    return (
        db.query(Result)
        .filter(Result.company_id == company_id)
        .order_by(Result.scraped_at.desc())
        .limit(100)
        .all()
    )
