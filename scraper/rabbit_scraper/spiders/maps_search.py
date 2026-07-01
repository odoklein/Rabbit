import re
import json
import scrapy
from urllib.parse import quote_plus
from rabbit_scraper.items import BusinessItem


class MapsSearchSpider(scrapy.Spider):
    name = "maps_search"

    def __init__(self, keyword="", location="", radius="5000",
                 max_results="100", job_id="0", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.keyword = keyword
        self.location = location
        self.radius = int(radius)
        self.max_results = int(max_results)
        self.job_id = int(job_id)
        self.collected = 0
        self.errors = 0

    def start_requests(self):
        query = quote_plus(f"{self.keyword} {self.location}")
        url = f"https://www.google.com/maps/search/{query}/"
        yield scrapy.Request(
            url,
            meta={
                "playwright": True,
                "playwright_include_page": True,
                "playwright_page_methods": [],
            },
            callback=self.parse,
            errback=self.errback_close_page,
        )

    async def parse(self, response):
        page = response.meta["playwright_page"]
        try:
            # Accept cookies if prompted
            try:
                accept_btn = await page.query_selector(
                    'button[aria-label*="Accept"], '
                    'button[aria-label*="Accepter"], '
                    'form[action*="consent"] button'
                )
                if accept_btn:
                    await accept_btn.click()
                    await page.wait_for_timeout(2000)
            except Exception:
                pass

            # Wait for the results feed
            feed_selector = 'div[role="feed"]'
            try:
                await page.wait_for_selector(feed_selector, timeout=15000)
            except Exception:
                self.logger.error("Results feed not found — page may have loaded differently")
                self.errors += 1
                return

            # Scroll the feed to load results
            prev_count = 0
            stale_scrolls = 0
            while self.collected < self.max_results and stale_scrolls < 5:
                await page.evaluate('''
                    (selector) => {
                        const feed = document.querySelector(selector);
                        if (feed) feed.scrollTop = feed.scrollHeight;
                    }
                ''', feed_selector)
                await page.wait_for_timeout(2000)

                result_links = await page.query_selector_all(
                    f'{feed_selector} a[href*="/maps/place/"]'
                )
                current_count = len(result_links)

                # Check for end-of-list indicator
                end_text = await page.evaluate('''
                    () => {
                        const el = document.querySelector('p.fontBodyMedium span');
                        return el ? el.textContent : '';
                    }
                ''')
                if "end of" in end_text.lower() or "fin des" in end_text.lower():
                    self.logger.info("Reached end of results list")
                    break

                if current_count == prev_count:
                    stale_scrolls += 1
                else:
                    stale_scrolls = 0
                prev_count = current_count

                self.logger.info(
                    f"Loaded {current_count} result links "
                    f"(target: {self.max_results})"
                )

            # Now collect all result links
            result_links = await page.query_selector_all(
                f'{feed_selector} a[href*="/maps/place/"]'
            )
            links_to_process = result_links[:self.max_results]
            self.logger.info(
                f"Processing {len(links_to_process)} results"
            )

            for i, link in enumerate(links_to_process):
                if self.collected >= self.max_results:
                    break
                try:
                    item = await self._extract_from_link(page, link, i)
                    if item:
                        self.collected += 1
                        yield item
                except Exception as e:
                    self.logger.warning(f"Error extracting result {i}: {e}")
                    self.errors += 1

        finally:
            await page.close()

    async def _extract_from_link(self, page, link, index):
        # Click the result to open detail panel
        await link.click()
        await page.wait_for_timeout(2500)

        current_url = page.url

        # Extract place_id from URL
        place_id = self._extract_place_id(current_url)
        if not place_id:
            place_id = f"unknown_{self.job_id}_{index}"

        # Extract coordinates from URL
        lat, lng = self._extract_coords(current_url)

        # Extract business details from the detail panel
        name = await self._get_text(page, 'h1')
        category = await self._get_text(
            page,
            'button[jsaction*="category"] span, '
            '[class*="fontBodyMedium"] span[jsan*="category"], '
            'h1 + div button span'
        )
        address = await self._get_aria_text(page, 'address', 'Adresse')
        phone = await self._get_aria_text(page, 'phone', 'phone')
        website = await self._get_link_href(page, 'authority', 'website')

        # Rating and review count
        rating = None
        review_count = None
        rating_text = await self._get_text(
            page, 'span[role="img"][aria-label*="star"], '
                  'span[role="img"][aria-label*="étoile"]'
        )
        if rating_text:
            rating_match = re.search(r'([\d,\.]+)', rating_text)
            if rating_match:
                rating = float(rating_match.group(1).replace(',', '.'))

        review_text = await self._get_text(
            page, 'span[aria-label*="avis"], span[aria-label*="review"]'
        )
        if review_text:
            review_match = re.search(r'([\d\s]+)', review_text)
            if review_match:
                review_count = int(review_match.group(1).replace(' ', ''))

        # If rating not found from aria, try the visible text
        if rating is None:
            try:
                rating_el = await page.query_selector(
                    'div.fontDisplayLarge, span.fontDisplayLarge'
                )
                if rating_el:
                    rt = await rating_el.text_content()
                    rt = rt.strip().replace(',', '.')
                    if re.match(r'^\d+\.?\d*$', rt):
                        rating = float(rt)
            except Exception:
                pass

        if review_count is None:
            try:
                review_el = await page.query_selector(
                    'span[aria-label*="("]'
                )
                if review_el:
                    rl = await review_el.get_attribute('aria-label') or ''
                    rm = re.search(r'\(([\d\s,.]+)\)', rl)
                    if rm:
                        review_count = int(
                            rm.group(1).replace(' ', '').replace(',', '').replace('.', '')
                        )
            except Exception:
                pass

        if not name:
            return None

        return BusinessItem(
            name=name,
            category=category,
            address=address,
            phone=phone,
            website=website,
            rating=rating,
            review_count=review_count,
            place_id=place_id,
            lat=lat,
            lng=lng,
            google_maps_url=current_url,
            raw_data={},
            job_id=self.job_id,
        )

    def _extract_place_id(self, url):
        match = re.search(r'place/[^/]+/([^/!@]+)', url)
        if match:
            return match.group(1)
        match = re.search(r'!1s(0x[0-9a-f]+:[0-9a-fx]+)', url)
        if match:
            return match.group(1)
        match = re.search(r'!1s([A-Za-z0-9_-]+)', url)
        if match:
            return match.group(1)
        return None

    def _extract_coords(self, url):
        match = re.search(r'@(-?\d+\.\d+),(-?\d+\.\d+)', url)
        if match:
            return float(match.group(1)), float(match.group(2))
        return None, None

    async def _get_text(self, page, selector):
        try:
            el = await page.query_selector(selector)
            if el:
                text = await el.text_content()
                return text.strip() if text else None
        except Exception:
            pass
        return None

    async def _get_aria_text(self, page, data_item_id, fallback_label):
        try:
            el = await page.query_selector(
                f'button[data-item-id="{data_item_id}"], '
                f'button[data-item-id^="{data_item_id}:"]'
            )
            if el:
                label = await el.get_attribute('aria-label')
                if label:
                    return label.strip()
                text = await el.text_content()
                return text.strip() if text else None
        except Exception:
            pass
        try:
            el = await page.query_selector(
                f'[aria-label*="{fallback_label}"]'
            )
            if el:
                label = await el.get_attribute('aria-label')
                return label.strip() if label else None
        except Exception:
            pass
        return None

    async def _get_link_href(self, page, data_item_id, fallback):
        try:
            el = await page.query_selector(
                f'a[data-item-id="{data_item_id}"]'
            )
            if el:
                href = await el.get_attribute('href')
                return href
        except Exception:
            pass
        try:
            el = await page.query_selector(
                f'a[aria-label*="{fallback}"], '
                f'a[data-item-id*="{fallback}"]'
            )
            if el:
                href = await el.get_attribute('href')
                return href
        except Exception:
            pass
        return None

    async def errback_close_page(self, failure):
        self.errors += 1
        self.logger.error(f"Request failed: {failure}")
        page = failure.request.meta.get("playwright_page")
        if page:
            await page.close()
