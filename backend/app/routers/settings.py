from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.database import get_db
from app.models import Setting
from app.schemas import SettingResponse, SettingsUpdate

router = APIRouter(prefix="/api/settings", tags=["parametres"])


@router.get("", response_model=list[SettingResponse])
async def get_settings(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Setting).order_by(Setting.key)
    )
    return result.scalars().all()


@router.put("", response_model=list[SettingResponse])
async def update_settings(
    payload: SettingsUpdate, db: AsyncSession = Depends(get_db)
):
    for key, value in payload.settings.items():
        stmt = pg_insert(Setting).values(
            key=key, value=value, updated_at=datetime.utcnow()
        ).on_conflict_do_update(
            index_elements=["key"],
            set_={"value": value, "updated_at": datetime.utcnow()},
        )
        await db.execute(stmt)
    await db.commit()

    result = await db.execute(
        select(Setting).order_by(Setting.key)
    )
    return result.scalars().all()
