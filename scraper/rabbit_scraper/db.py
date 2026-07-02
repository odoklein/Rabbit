"""Direct PostgreSQL access for the scraper.

The scraper is a separate process from the backend, so instead of importing the
backend's SQLAlchemy models it talks to Postgres directly with psycopg over the
host-published port (127.0.0.1:5432 by default, from DATABASE_HOST_URL).
"""
from __future__ import annotations

import os

import psycopg


def _dsn() -> str:
    dsn = os.environ.get("DATABASE_HOST_URL", "postgresql://rabbit:rabbit@127.0.0.1:5432/rabbit")
    # psycopg wants the plain postgresql:// scheme (strip any SQLAlchemy driver).
    return dsn.replace("postgresql+psycopg://", "postgresql://").replace(
        "postgresql+psycopg2://", "postgresql://"
    )


def connect() -> psycopg.Connection:
    return psycopg.connect(_dsn(), autocommit=False)


def load_runtime_settings() -> dict:
    """Read the singleton settings row so UI changes take effect on next run."""
    defaults = {
        "concurrency": int(os.environ.get("CONCURRENCY", 4)),
        "timeout": int(os.environ.get("DOWNLOAD_TIMEOUT", 60)),
        "retries": int(os.environ.get("RETRIES", 3)),
        "proxy_url": os.environ.get("PROXY_URL", ""),
        "proxy_rotation": os.environ.get("PROXY_ROTATION", "true").lower() == "true",
        "google_delay": float(os.environ.get("GOOGLE_DELAY", 2.0)),
        "playwright_headless": os.environ.get("PLAYWRIGHT_HEADLESS", "true").lower() == "true",
        "user_agent": os.environ.get("USER_AGENT", ""),
    }
    try:
        with connect() as conn, conn.cursor(row_factory=psycopg.rows.dict_row) as cur:
            cur.execute(
                "SELECT concurrency, timeout, retries, proxy_url, proxy_rotation, "
                "google_delay, playwright_headless, user_agent FROM settings WHERE id = 1"
            )
            row = cur.fetchone()
            if row:
                defaults.update({k: v for k, v in row.items() if v is not None})
    except Exception:  # noqa: BLE001  (DB may be unavailable at bootstrap)
        pass
    return defaults


def log(conn: psycopg.Connection, level: str, message: str, job_id: int | None) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO logs (level, source, message, job_id, created_at) "
            "VALUES (%s, 'scraper', %s, %s, NOW())",
            (level, message[:8000], job_id),
        )
    conn.commit()


def job_started(conn: psycopg.Connection, job_id: int) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE jobs SET status = 'running', started_at = COALESCE(started_at, NOW()) "
            "WHERE id = %s",
            (job_id,),
        )
    conn.commit()


def job_finished(
    conn: psycopg.Connection, job_id: int, status: str, scraped: int, new: int
) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE jobs SET status = %s, items_scraped = %s, items_new = %s, "
            "finished_at = NOW(), "
            "duration_seconds = EXTRACT(EPOCH FROM (NOW() - COALESCE(started_at, created_at))) "
            "WHERE id = %s",
            (status, scraped, new, job_id),
        )
    conn.commit()


def upsert_company(conn: psycopg.Connection, item: dict) -> tuple[int, bool]:
    """Insert or update a company; returns (company_id, is_new)."""
    from psycopg.types.json import Jsonb

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO companies
                (place_id, name, category, website, emails, phones, address, city,
                 country, latitude, longitude, rating, reviews, gmaps_url,
                 opening_hours, raw, source, keyword, first_seen, last_seen)
            VALUES
                (%(place_id)s, %(name)s, %(category)s, %(website)s, %(emails)s, %(phones)s,
                 %(address)s, %(city)s, %(country)s, %(latitude)s, %(longitude)s, %(rating)s,
                 %(reviews)s, %(gmaps_url)s, %(opening_hours)s, %(raw)s, %(source)s,
                 %(keyword)s, NOW(), NOW())
            ON CONFLICT (name, address) DO UPDATE SET
                category = COALESCE(EXCLUDED.category, companies.category),
                website  = COALESCE(EXCLUDED.website, companies.website),
                emails   = CASE WHEN cardinality(EXCLUDED.emails) > 0 THEN EXCLUDED.emails ELSE companies.emails END,
                phones   = CASE WHEN cardinality(EXCLUDED.phones) > 0 THEN EXCLUDED.phones ELSE companies.phones END,
                rating   = COALESCE(EXCLUDED.rating, companies.rating),
                reviews  = COALESCE(EXCLUDED.reviews, companies.reviews),
                opening_hours = COALESCE(EXCLUDED.opening_hours, companies.opening_hours),
                raw = EXCLUDED.raw,
                last_seen = NOW()
            RETURNING id, (xmax = 0) AS inserted
            """,
            {
                "place_id": item.get("place_id"),
                "name": item.get("name"),
                "category": item.get("category"),
                "website": item.get("website"),
                "emails": item.get("emails") or [],
                "phones": item.get("phones") or [],
                "address": item.get("address"),
                "city": item.get("city"),
                "country": item.get("country"),
                "latitude": item.get("latitude"),
                "longitude": item.get("longitude"),
                "rating": item.get("rating"),
                "reviews": item.get("reviews"),
                "gmaps_url": item.get("gmaps_url"),
                "opening_hours": Jsonb(item["opening_hours"]) if item.get("opening_hours") else None,
                "raw": Jsonb(item.get("raw") or {}),
                "source": item.get("source") or "google_maps",
                "keyword": item.get("keyword"),
            },
        )
        cid, inserted = cur.fetchone()
    conn.commit()
    return cid, bool(inserted)


def add_result(conn: psycopg.Connection, job_id: int, company_id: int, payload: dict, is_new: bool) -> None:
    from psycopg.types.json import Jsonb

    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO results (job_id, company_id, payload, is_new, scraped_at) "
            "VALUES (%s, %s, %s, %s, NOW())",
            (job_id, company_id, Jsonb(payload), is_new),
        )
    conn.commit()
