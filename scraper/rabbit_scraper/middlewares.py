import os
import re
import time
import logging
import random
from scrapy import signals
from scrapy.exceptions import IgnoreRequest
from scrapy.downloadermiddlewares.retry import RetryMiddleware

logger = logging.getLogger(__name__)


class ProxyRotationMiddleware:

    def __init__(self, proxy_pool_url):
        self.proxy_pool_url = proxy_pool_url
        self.blocked_patterns = [
            re.compile(r'captcha', re.I),
            re.compile(r'unusual traffic', re.I),
            re.compile(r'trafic inhabituel', re.I),
            re.compile(r'blocked', re.I),
            re.compile(r'access denied', re.I),
        ]

    @classmethod
    def from_crawler(cls, crawler):
        proxy_url = crawler.settings.get(
            "PROXY_POOL_URL",
            os.environ.get("PROXY_POOL_URL", ""),
        )
        mw = cls(proxy_url)
        return mw

    def process_request(self, request, spider):
        if not self.proxy_pool_url:
            return None
        request.meta["proxy"] = self.proxy_pool_url
        return None

    def process_response(self, request, response, spider):
        if response.status == 429:
            logger.warning(
                f"Rate limited (429) on {request.url} — will retry"
            )
            spider.errors = getattr(spider, "errors", 0)
            return self._retry_request(request, spider, "429 rate limited")

        if response.status == 200 and hasattr(response, 'text'):
            body = response.text[:5000]
            for pattern in self.blocked_patterns:
                if pattern.search(body):
                    logger.warning(
                        f"Block/CAPTCHA detected on {request.url}"
                    )
                    return self._retry_request(
                        request, spider, "CAPTCHA/block detected"
                    )

        return response

    def process_exception(self, request, exception, spider):
        logger.warning(f"Proxy error on {request.url}: {exception}")
        return self._retry_request(request, spider, str(exception))

    def _retry_request(self, request, spider, reason):
        retries = request.meta.get("proxy_retries", 0)
        max_retries = 3
        if retries >= max_retries:
            logger.error(
                f"Max proxy retries reached for {request.url}: {reason}"
            )
            spider.errors = getattr(spider, "errors", 0) + 1
            raise IgnoreRequest(f"Max retries: {reason}")

        new_request = request.copy()
        new_request.meta["proxy_retries"] = retries + 1
        new_request.dont_filter = True
        logger.info(
            f"Retry {retries + 1}/{max_retries} for {request.url}: {reason}"
        )
        return new_request


class RateLimitMiddleware:

    def __init__(self, delay):
        self.delay = delay
        self.last_request_time = {}

    @classmethod
    def from_crawler(cls, crawler):
        delay = crawler.settings.getfloat("DOWNLOAD_DELAY", 2.0)
        return cls(delay)

    def process_request(self, request, spider):
        domain = request.url.split("/")[2] if "/" in request.url else ""
        now = time.time()
        last = self.last_request_time.get(domain, 0)
        wait = self.delay - (now - last)
        if wait > 0:
            jitter = random.uniform(0, self.delay * 0.3)
            time.sleep(wait + jitter)
        self.last_request_time[domain] = time.time()
        return None
