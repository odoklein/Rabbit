from datetime import datetime, timezone
from fastapi import APIRouter
import httpx

from app.config import settings
from app.schemas import ProxyStatus

router = APIRouter(prefix="/api/proxies", tags=["proxies"])


@router.get("", response_model=ProxyStatus)
async def get_proxy_status():
    proxy_url = settings.proxy_pool_url
    if not proxy_url:
        return ProxyStatus(
            url="Non configuré",
            status="inactif",
            last_checked=datetime.now(timezone.utc),
        )

    masked = _mask_url(proxy_url)

    try:
        async with httpx.AsyncClient(
            proxies={"all://": proxy_url}, timeout=10
        ) as client:
            resp = await client.get("https://httpbin.org/ip")
            if resp.status_code == 200:
                return ProxyStatus(
                    url=masked,
                    status="actif",
                    last_checked=datetime.now(timezone.utc),
                )
    except Exception:
        pass

    return ProxyStatus(
        url=masked,
        status="inactif",
        last_checked=datetime.now(timezone.utc),
    )


def _mask_url(url: str) -> str:
    if "@" in url:
        parts = url.split("@")
        return f"***@{parts[-1]}"
    return url
