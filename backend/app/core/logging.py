"""Structured JSON logging + a helper to persist events to the logs table."""
from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)


def db_log(db, level: str, source: str, message: str, job_id: int | None = None) -> None:
    """Persist an event to the logs table (best-effort)."""
    from app.models import Log, LogLevel

    try:
        db.add(
            Log(
                level=LogLevel(level),
                source=source,
                message=message[:8000],
                job_id=job_id,
            )
        )
        db.commit()
    except Exception:  # noqa: BLE001
        db.rollback()
