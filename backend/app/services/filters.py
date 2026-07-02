"""Shared query builder for browsing/exporting companies.

Used by both GET /api/results and POST /api/export so the export honours
exactly the same filter surface the user sees in the table.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Query

from app.models import Company

SORTABLE = {
    "name": Company.name,
    "category": Company.category,
    "city": Company.city,
    "country": Company.country,
    "rating": Company.rating,
    "reviews": Company.reviews,
    "first_seen": Company.first_seen,
    "last_seen": Company.last_seen,
}


def apply_filters(query: Query, f: dict[str, Any]) -> Query:
    def _get(k: str):
        v = f.get(k)
        return v if v not in ("", None) else None

    if (search := _get("search")) is not None:
        like = f"%{search}%"
        query = query.filter(
            or_(
                Company.name.ilike(like),
                Company.address.ilike(like),
                Company.website.ilike(like),
                Company.category.ilike(like),
            )
        )
    if (country := _get("country")) is not None:
        query = query.filter(Company.country.ilike(country))
    if (city := _get("city")) is not None:
        query = query.filter(Company.city.ilike(city))
    if (keyword := _get("keyword")) is not None:
        query = query.filter(Company.keyword.ilike(f"%{keyword}%"))
    if (category := _get("category")) is not None:
        query = query.filter(Company.category.ilike(f"%{category}%"))

    if _truthy(f.get("has_phone")):
        query = query.filter(func.cardinality(Company.phones) > 0)
    if _truthy(f.get("has_website")):
        query = query.filter(Company.website.isnot(None), Company.website != "")
    if _truthy(f.get("has_email")):
        query = query.filter(func.cardinality(Company.emails) > 0)

    if (rating := _get("rating_min")) is not None:
        query = query.filter(Company.rating >= float(rating))
    if (reviews := _get("reviews_min")) is not None:
        query = query.filter(Company.reviews >= int(reviews))

    if (date_from := _get("date_from")) is not None:
        query = query.filter(Company.first_seen >= _parse_date(date_from))
    if (date_to := _get("date_to")) is not None:
        query = query.filter(Company.first_seen <= _parse_date(date_to))

    return query


def apply_sort(query: Query, sort: str | None, order: str | None) -> Query:
    col = SORTABLE.get(sort or "last_seen", Company.last_seen)
    return query.order_by(col.asc() if (order or "desc").lower() == "asc" else col.desc())


def _truthy(v: Any) -> bool:
    return str(v).lower() in ("1", "true", "yes", "on") if v is not None else False


def _parse_date(v: str) -> datetime:
    return datetime.fromisoformat(v.replace("Z", "+00:00"))
