"""Thin client over the Scrapyd HTTP API (host, 127.0.0.1:6800)."""
from __future__ import annotations

import httpx

from app.config import settings


class ScrapydError(RuntimeError):
    pass


def _url(path: str) -> str:
    return f"{settings.scrapyd_url.rstrip('/')}/{path.lstrip('/')}"


def schedule(job) -> str:
    """Schedule a spider run for ``job`` and return the Scrapyd job id.

    Spider args mirror the Job row so the spider is fully parameterized.
    """
    data = {
        "project": settings.scrapyd_project,
        "spider": settings.scrapyd_spider,
        "job_id": str(job.id),
        "keyword": job.keyword,
        "location": job.location,
        "language": job.language,
        "country": job.country,
        "max_results": str(job.max_results),
        "concurrency": str(job.concurrency),
        "timeout": str(job.timeout),
    }
    if job.proxy:
        data["proxy"] = job.proxy
    try:
        resp = httpx.post(_url("schedule.json"), data=data, timeout=15)
        resp.raise_for_status()
        body = resp.json()
    except (httpx.HTTPError, ValueError) as e:  # noqa: BLE001
        raise ScrapydError(f"schedule failed: {e}") from e
    if body.get("status") != "ok":
        raise ScrapydError(f"schedule rejected: {body}")
    return body["jobid"]


def cancel(scrapyd_job_id: str) -> None:
    try:
        httpx.post(
            _url("cancel.json"),
            data={"project": settings.scrapyd_project, "job": scrapyd_job_id},
            timeout=15,
        )
    except httpx.HTTPError as e:  # noqa: BLE001
        raise ScrapydError(f"cancel failed: {e}") from e


def status() -> dict:
    """Return Scrapyd daemon status (used by /api/health and /api/status)."""
    try:
        resp = httpx.get(_url("daemonstatus.json"), timeout=2)
        resp.raise_for_status()
        return resp.json()
    except (httpx.HTTPError, ValueError) as e:  # noqa: BLE001
        raise ScrapydError(str(e)) from e


def is_alive() -> bool:
    try:
        return status().get("status") == "ok"
    except ScrapydError:
        return False
