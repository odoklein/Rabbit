"""Downloader middlewares: proxy rotation + block/CAPTCHA/429 detection."""
from __future__ import annotations

import logging
import random

from scrapy import signals
from scrapy.exceptions import IgnoreRequest

logger = logging.getLogger(__name__)

# Signatures that indicate Google is blocking / challenging us.
BLOCK_MARKERS = (
    "unusual traffic",
    "/sorry/",
    "recaptcha",
    "g-recaptcha",
    "captcha-form",
    "our systems have detected",
)
CONSENT_MARKERS = ("consent.google.com", "before you continue")


class ProxyRotationMiddleware:
    """Rotate through a pool of proxies for Playwright contexts / plain requests.

    The pool comes from the spider's runtime settings (``PROXY_URL`` may hold a
    single proxy or a comma-separated list). Rotation is per-request when
    enabled, otherwise the first proxy is pinned.
    """

    def __init__(self, proxies: list[str], rotate: bool):
        self.proxies = proxies
        self.rotate = rotate
        self._idx = 0

    @classmethod
    def from_crawler(cls, crawler):
        raw = crawler.settings.get("PROXY_URL", "") or ""
        proxies = [p.strip() for p in raw.split(",") if p.strip()]
        rotate = crawler.settings.getbool("PROXY_ROTATION", True)
        return cls(proxies, rotate)

    def _pool(self, spider) -> list[str]:
        # A per-job proxy (spider.proxy) overrides the global settings pool.
        job_proxy = getattr(spider, "proxy", "") or ""
        if job_proxy:
            return [p.strip() for p in job_proxy.split(",") if p.strip()]
        return self.proxies

    def _next(self, spider) -> str | None:
        pool = self._pool(spider)
        if not pool:
            return None
        return random.choice(pool) if self.rotate else pool[0]

    def process_request(self, request, spider):
        proxy = self._next(spider)
        if not proxy:
            return None
        # Playwright requests: pass proxy via a per-request context config so each
        # retry can pick a fresh exit IP.
        if request.meta.get("playwright"):
            ctx = dict(request.meta.get("playwright_context_kwargs") or {})
            ctx["proxy"] = _playwright_proxy(proxy)
            # Per-proxy contexts aren't the "default" context, so carry the SOCS
            # consent cookie here too (skips Google's consent interstitial).
            ctx.setdefault("storage_state", {"cookies": [_socs_cookie()]})
            request.meta["playwright_context_kwargs"] = ctx
            # unique context name per proxy so contexts aren't reused across IPs
            request.meta.setdefault("playwright_context", f"ctx-{abs(hash(proxy)) % 9999}")
        else:
            request.meta["proxy"] = proxy
        return None


class BlockDetectionMiddleware:
    """Detect 429 / CAPTCHA / consent pages and retry with a rotated proxy."""

    def __init__(self, max_retries: int):
        self.max_retries = max_retries

    @classmethod
    def from_crawler(cls, crawler):
        mw = cls(crawler.settings.getint("RETRIES", 3))
        crawler.signals.connect(mw.spider_opened, signal=signals.spider_opened)
        return mw

    def spider_opened(self, spider):
        spider.blocked_count = 0

    def process_response(self, request, response, spider):
        text = ""
        try:
            text = response.text[:5000].lower()
        except Exception:  # noqa: BLE001  (binary/empty responses)
            text = ""

        blocked = response.status == 429 or any(m in text for m in BLOCK_MARKERS)
        consent = any(m in (response.url + text) for m in CONSENT_MARKERS)

        if blocked:
            spider.blocked_count = getattr(spider, "blocked_count", 0) + 1
            retries = request.meta.get("block_retries", 0)
            logger.warning("Block/CAPTCHA detected (%s) at %s", response.status, response.url)
            if retries < self.max_retries:
                new = request.copy()
                new.meta["block_retries"] = retries + 1
                new.dont_filter = True
                # nudge context rotation
                new.meta.pop("playwright_context", None)
                return new
            raise IgnoreRequest(f"blocked after {retries} retries: {response.url}")

        if consent:
            logger.info("Consent interstitial encountered at %s", response.url)
        return response


def _socs_cookie() -> dict:
    """Google SOCS consent cookie (skips the consent interstitial)."""
    import os

    return {
        "name": "SOCS",
        "value": os.environ.get("RABBIT_SOCS", "CAESHAgBEhIaAB"),
        "domain": ".google.com",
        "path": "/",
        "secure": True,
        "sameSite": "Lax",
        "expires": -1,
    }


def _playwright_proxy(proxy: str) -> dict:
    """Convert a proxy URL (http://user:pass@host:port) to Playwright's dict."""
    from urllib.parse import urlparse

    p = urlparse(proxy)
    server = f"{p.scheme}://{p.hostname}:{p.port}" if p.port else f"{p.scheme}://{p.hostname}"
    cfg = {"server": server}
    if p.username:
        cfg["username"] = p.username
    if p.password:
        cfg["password"] = p.password
    return cfg
