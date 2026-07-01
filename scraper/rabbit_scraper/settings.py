import os
from dotenv import load_dotenv

load_dotenv()

BOT_NAME = "rabbit_scraper"
SPIDER_MODULES = ["rabbit_scraper.spiders"]
NEWSPIDER_MODULE = "rabbit_scraper.spiders"

TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"

DOWNLOAD_HANDLERS = {
    "http": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
    "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
}

PLAYWRIGHT_BROWSER_TYPE = "chromium"
PLAYWRIGHT_LAUNCH_OPTIONS = {
    "headless": True,
    "args": [
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--disable-blink-features=AutomationControlled",
    ],
}

CONCURRENT_REQUESTS = 4
DOWNLOAD_DELAY = 2.0
RANDOMIZE_DOWNLOAD_DELAY = True
ROBOTSTXT_OBEY = False

ITEM_PIPELINES = {
    "rabbit_scraper.pipelines.PostgresDedupPipeline": 300,
}

DOWNLOADER_MIDDLEWARES = {
    "rabbit_scraper.middlewares.ProxyRotationMiddleware": 350,
    "rabbit_scraper.middlewares.RateLimitMiddleware": 400,
}

LOG_LEVEL = "INFO"
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"

SCRAPER_DATABASE_URL = os.environ.get(
    "SCRAPER_DATABASE_URL",
    "postgresql://rabbit:rabbit@127.0.0.1:5432/rabbit",
)
PROXY_POOL_URL = os.environ.get("PROXY_POOL_URL", "")
