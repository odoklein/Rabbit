from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.database import get_db
from app.models import Setting, User
from app.schemas import SettingOut, SettingUpdate

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _get_or_create(db: Session) -> Setting:
    s = db.get(Setting, 1)
    if s is None:
        s = Setting(id=1)
        db.add(s)
        db.commit()
        db.refresh(s)
    return s


@router.get("", response_model=SettingOut)
def get_settings(db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> Setting:
    return _get_or_create(db)


@router.put("", response_model=SettingOut)
def update_settings(
    body: SettingUpdate, db: Session = Depends(get_db), _: User = Depends(require_admin)
) -> Setting:
    s = _get_or_create(db)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(s, field, value)
    db.commit()
    db.refresh(s)
    return s
