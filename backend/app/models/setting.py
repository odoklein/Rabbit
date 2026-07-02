from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Setting(Base):
    """Singleton settings row (id == 1) editable from the UI."""

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(primary_key=True, default=1)

    concurrency: Mapped[int] = mapped_column(Integer, default=4)
    timeout: Mapped[int] = mapped_column(Integer, default=60)
    retries: Mapped[int] = mapped_column(Integer, default=3)
    proxy_url: Mapped[str] = mapped_column(String(512), default="")
    proxy_rotation: Mapped[bool] = mapped_column(Boolean, default=True)
    google_delay: Mapped[float] = mapped_column(Float, default=2.0)
    playwright_headless: Mapped[bool] = mapped_column(Boolean, default=True)
    user_agent: Mapped[str] = mapped_column(String(512), default="")
    workers: Mapped[int] = mapped_column(Integer, default=2)
    export_format: Mapped[str] = mapped_column(String(16), default="csv")

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
