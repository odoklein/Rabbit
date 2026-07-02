from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.services import scrapyd_client

router = APIRouter(prefix="/api", tags=["monitoring"])


def _db_ok(db: Session) -> bool:
    try:
        db.execute(text("SELECT 1"))
        return True
    except Exception:  # noqa: BLE001
        return False


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    """Liveness + dependency check. Public (no auth) so Caddy/monitors can poll."""
    db_ok = _db_ok(db)
    scrapyd_ok = scrapyd_client.is_alive()
    status = "ok" if (db_ok and scrapyd_ok) else "degraded"
    return {
        "status": status,
        "database": "ok" if db_ok else "down",
        "scrapyd": "ok" if scrapyd_ok else "down",
        "proxy": "configured" if settings.proxy_url else "not set",
    }


@router.get("/version")
def version() -> dict:
    return {"name": "rabbit", "version": settings.app_version, "env": settings.rabbit_env}


@router.get("/status")
def status(db: Session = Depends(get_db)) -> dict:
    scrapyd = {}
    try:
        scrapyd = scrapyd_client.status()
    except scrapyd_client.ScrapydError as e:
        scrapyd = {"status": "error", "detail": str(e)}
    return {
        "database": "ok" if _db_ok(db) else "down",
        "scrapyd": scrapyd,
        "version": settings.app_version,
    }
