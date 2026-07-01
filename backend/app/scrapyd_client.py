import httpx
import logging
from app.config import settings

logger = logging.getLogger(__name__)

PROJECT_NAME = "rabbit"
SPIDER_NAME = "maps_search"


class ScrapydClient:

    def __init__(self, base_url: str = None):
        self.base_url = (base_url or settings.scrapyd_url).rstrip("/")

    async def schedule_job(
        self, keyword: str, location: str, radius: int,
        max_results: int, job_id: int,
    ) -> str | None:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                f"{self.base_url}/schedule.json",
                data={
                    "project": PROJECT_NAME,
                    "spider": SPIDER_NAME,
                    "keyword": keyword,
                    "location": location,
                    "radius": str(radius),
                    "max_results": str(max_results),
                    "job_id": str(job_id),
                },
            )
            data = resp.json()
            if data.get("status") == "ok":
                return data.get("jobid")
            logger.error(f"Scrapyd schedule error: {data}")
            return None

    async def cancel_job(self, scrapyd_job_id: str) -> bool:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                f"{self.base_url}/cancel.json",
                data={
                    "project": PROJECT_NAME,
                    "job": scrapyd_job_id,
                },
            )
            data = resp.json()
            return data.get("status") == "ok"

    async def list_jobs(self) -> dict:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                f"{self.base_url}/listjobs.json",
                params={"project": PROJECT_NAME},
            )
            return resp.json()

    async def daemon_status(self) -> dict:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.get(
                    f"{self.base_url}/daemonstatus.json"
                )
                return resp.json()
        except Exception as e:
            logger.warning(f"Scrapyd unreachable: {e}")
            return {"status": "error", "message": str(e)}


scrapyd = ScrapydClient()
