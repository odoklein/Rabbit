"""Export collected companies to CSV / Excel / JSON."""
from __future__ import annotations

import csv
import io
import json

from app.models import Company

COLUMNS = [
    "id", "name", "category", "website", "emails", "phones", "address", "city",
    "country", "rating", "reviews", "latitude", "longitude", "source", "keyword",
    "gmaps_url", "first_seen", "last_seen",
]


def _row(c: Company) -> dict:
    return {
        "id": c.id,
        "name": c.name,
        "category": c.category or "",
        "website": c.website or "",
        "emails": "; ".join(c.emails or []),
        "phones": "; ".join(c.phones or []),
        "address": c.address or "",
        "city": c.city or "",
        "country": c.country or "",
        "rating": c.rating if c.rating is not None else "",
        "reviews": c.reviews if c.reviews is not None else "",
        "latitude": c.latitude if c.latitude is not None else "",
        "longitude": c.longitude if c.longitude is not None else "",
        "source": c.source,
        "keyword": c.keyword or "",
        "gmaps_url": c.gmaps_url or "",
        "first_seen": c.first_seen.isoformat() if c.first_seen else "",
        "last_seen": c.last_seen.isoformat() if c.last_seen else "",
    }


def to_csv(companies: list[Company]) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=COLUMNS)
    writer.writeheader()
    for c in companies:
        writer.writerow(_row(c))
    return buf.getvalue().encode("utf-8")


def to_json(companies: list[Company]) -> bytes:
    return json.dumps([_row(c) for c in companies], indent=2, default=str).encode("utf-8")


def to_xlsx(companies: list[Company]) -> bytes:
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "companies"
    ws.append(COLUMNS)
    for c in companies:
        row = _row(c)
        ws.append([row[col] for col in COLUMNS])
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


MEDIA_TYPES = {
    "csv": "text/csv",
    "json": "application/json",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


def render(fmt: str, companies: list[Company]) -> tuple[bytes, str]:
    if fmt == "csv":
        return to_csv(companies), MEDIA_TYPES["csv"]
    if fmt == "json":
        return to_json(companies), MEDIA_TYPES["json"]
    if fmt == "xlsx":
        return to_xlsx(companies), MEDIA_TYPES["xlsx"]
    raise ValueError(f"unsupported export format: {fmt}")
