"""Scrapy settings. Runtime knobs (proxy, delay, concurrency, headless, UA) are
loaded from the Rabbit `settings` table so the UI controls scraper behaviour."""
from __future__ import annotations

from rabbit_scraper.db import load_runtime_settings

_rt = load_runtime_settings()

BOT_NAME = "rabbit_scraper"
SPIDER_MODULES = ["rabbit_scraper.spiders"]
NEWSPIDER_MODULE = "rabbit_scraper.spiders"

ROBOTSTXT_OBEY = False
TELNETCONSOLE_ENABLED = False
LOG_LEVEL = "INFO"

# ── Concurrency / politeness (from UI settings) ──────────────────────────────
CONCURRENT_REQUESTS = _rt["concurrency"]
CONCURRENT_REQUESTS_PER_DOMAIN = _rt["concurrency"]
DOWNLOAD_DELAY = _rt["google_delay"]
RANDOMIZE_DOWNLOAD_DELAY = True
DOWNLOAD_TIMEOUT = _rt["timeout"]
RETRY_ENABLED = True
RETRY_TIMES = _rt["retries"]
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = _rt["google_delay"]
AUTOTHROTTLE_MAX_DELAY = 30

USER_AGENT = _rt["user_agent"] or (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

# Custom settings surfaced to middlewares
PROXY_URL = _rt["proxy_url"]
PROXY_ROTATION = _rt["proxy_rotation"]
RETRIES = _rt["retries"]

# ── Playwright download handler ──────────────────────────────────────────────
DOWNLOAD_HANDLERS = {
    "http": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
    "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
}
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
PLAYWRIGHT_BROWSER_TYPE = "chromium"
PLAYWRIGHT_LAUNCH_OPTIONS = {
    "headless": bool(_rt["playwright_headless"]),
    "args": ["--no-sandbox", "--disable-dev-shm-usage", "--disable-blink-features=AutomationControlled"],
}
PLAYWRIGHT_DEFAULT_NAVIGATION_TIMEOUT = _rt["timeout"] * 1000
PLAYWRIGHT_MAX_CONTEXTS = max(2, _rt["concurrency"])
PLAYWRIGHT_ABORT_REQUEST = None  # handled in-spider

# Seed Google's SOCS consent cookie at CONTEXT creation so every page (search +
# each place detail) skips the consent interstitial — not just the first request.
import os as _os  # noqa: E402

_SOCS = _os.environ.get("RABBIT_SOCS", "CAESHAgBEhIaAB")
_SOCS_COOKIE = {
    "name": "SOCS",
    "value": _SOCS,
    "domain": ".google.com",
    "path": "/",
    "secure": True,
    "sameSite": "Lax",
    "expires": -1,
}
PLAYWRIGHT_CONTEXTS = {
    "default": {"storage_state": {"cookies": [_SOCS_COOKIE]}},
}

# ── Middlewares & pipelines ──────────────────────────────────────────────────
DOWNLOADER_MIDDLEWARES = {
    "rabbit_scraper.middlewares.ProxyRotationMiddleware": 350,
    "rabbit_scraper.middlewares.BlockDetectionMiddleware": 560,
}
ITEM_PIPELINES = {
    "rabbit_scraper.pipelines.PostgresPipeline": 300,
}

REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
FEED_EXPORT_ENCODING = "utf-8"
