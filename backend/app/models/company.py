from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Company(Base):
    """Canonical, de-duplicated business record."""

    __tablename__ = "companies"
    __table_args__ = (
        UniqueConstraint("place_id", name="uq_company_place_id"),
        UniqueConstraint("name", "address", name="uq_company_name_address"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Stable Google identifier when available; falls back to (name, address) dedup.
    place_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)

    name: Mapped[str] = mapped_column(String(512), index=True)
    category: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    website: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    emails: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    phones: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)

    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    city: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    country: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)

    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)

    rating: Mapped[float | None] = mapped_column(Float, nullable=True, index=True)
    reviews: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)

    gmaps_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    opening_hours: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    raw: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    source: Mapped[str] = mapped_column(String(64), default="google_maps")
    keyword: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)

    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    results: Mapped[list["Result"]] = relationship(back_populates="company")  # noqa: F821
