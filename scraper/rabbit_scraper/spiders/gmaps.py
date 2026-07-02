"""Google Maps spider (Playwright-driven).

Best-effort by nature: Google Maps' DOM is obfuscated and changes often, and
anti-bot challenges may throttle results. We anchor on the most stable hooks
available (``data-item-id`` attributes, place-URL structure) and degrade
gracefully when a field is missing.

Spider args (passed by the backend via Scrapyd ``schedule.json``):
    job_id, keyword, location, language, country, max_results, timeout, proxy
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

import scrapy

# Place-detail URLs carry coordinates as !3d<lat>!4d<lng>; the map viewport uses
# @lat,lng. Prefer the former (it's the place's own location).
COORD_BANG_RE = re.compile(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)")
COORD_AT_RE = re.compile(r"@(-?\d+\.\d+),(-?\d+\.\d+)")
PLACE_ID_RE = re.compile(r"!1s(0x[0-9a-fA-F]+:0x[0-9a-fA-F]+)")
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
POSTCODE_CITY_RE = re.compile(r"^\s*\d{3,6}\s+(.+)$")


class GmapsSpider(scrapy.Spider):
    name = "gmaps"

    def __init__(
        self,
        job_id=0,
        keyword="",
        location="",
        language="en",
        country="us",
        max_results=100,
        timeout=60,
        proxy="",
        follow_website_for_email="true",
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.job_id = int(job_id)
        self.keyword = keyword
        self.location = location
        self.language = language or "en"
        self.country = country or "us"
        self.max_results = int(max_results)
        self.nav_timeout = int(timeout) * 1000
        self.proxy = proxy or ""
        self.follow_website = str(follow_website_for_email).lower() == "true"
        self._finish_reason = "finished"
        self._seen: set[str] = set()
        self._emitted = 0

    # ── entrypoint ───────────────────────────────────────────────────────────
    def start_requests(self):
        query = quote_plus(f"{self.keyword} {self.location}".strip())
        url = f"https://www.google.com/maps/search/{query}/?hl={self.language}&gl={self.country}"
        yield scrapy.Request(
            url,
            callback=self.parse_results,
            errback=self.errback,
            dont_filter=True,
            # The SOCS consent cookie is seeded at context creation (see
            # settings.PLAYWRIGHT_CONTEXTS), so every page skips the interstitial.
            meta={
                "playwright": True,
                "playwright_include_page": True,
                "playwright_page_goto_kwargs": {"wait_until": "domcontentloaded"},
            },
        )

    # ── results feed ─────────────────────────────────────────────────────────
    async def parse_results(self, response):
        page = response.meta["playwright_page"]
        try:
            await self._dismiss_consent(page)
            # If we're still stuck on the consent domain (click didn't take),
            # re-navigate once — the consent cookie is set by now.
            if "consent." in page.url or "/sorry/" in page.url:
                query = quote_plus(f"{self.keyword} {self.location}".strip())
                url = f"https://www.google.com/maps/search/{query}/?hl={self.language}&gl={self.country}"
                try:
                    await page.goto(url, wait_until="domcontentloaded", timeout=self.nav_timeout)
                    await page.wait_for_timeout(2000)
                except Exception:  # noqa: BLE001
                    pass
            links = await self._scroll_and_collect(page)
        finally:
            await page.close()

        self.logger.info("Collected %d place links for job %s", len(links), self.job_id)
        for href in links[: self.max_results]:
            yield scrapy.Request(
                href,
                callback=self.parse_place,
                errback=self.errback,
                dont_filter=True,
                meta={
                    "playwright": True,
                    "playwright_include_page": True,
                    "playwright_page_goto_kwargs": {"wait_until": "domcontentloaded"},
                },
            )

    async def _dismiss_consent(self, page):
        """Click through the EU consent interstitial if present.

        Google's consent page varies a lot; try role/text matching first, then
        CSS fallbacks, then submitting the consent form directly.
        """
        import re as _re

        if "consent." not in page.url and "/sorry/" not in page.url:
            # Consent may also appear as an in-page dialog; still try, cheaply.
            pass
        async def _after_click():
            # After posting consent, Google auto-redirects consent.google.com/save
            # -> the original /maps/ URL. A short settle wait lets that complete
            # (waiting on an explicit URL predicate proved unreliable here).
            await page.wait_for_timeout(3500)

        try:
            # 1) role/text based. "Reject all" is unambiguous (single match);
            # "Accept all" is duplicated in the DOM, so try Reject first.
            self.logger.info("consent: handling page %s", page.url[:70])
            for name in (r"^Reject all$", r"^Accept all$", r"I agree", r"^Agree$"):
                try:
                    btn = page.get_by_role("button", name=_re.compile(name, _re.I))
                    cnt = await btn.count()
                    if cnt > 0:
                        await btn.first.click(timeout=4000)
                        await _after_click()
                        self.logger.info("consent: clicked %r (matches=%d) -> %s", name, cnt, page.url[:70])
                        return
                except Exception as e:  # noqa: BLE001
                    self.logger.info("consent: %r click failed: %s", name, repr(e)[:120])
                    continue
            # 2) CSS fallbacks
            for sel in (
                'button[aria-label="Reject all"]',
                'button[aria-label="Accept all"]',
                'form[action*="consent"] button[jsname]',
                'form[action*="consent"] button',
            ):
                btn = await page.query_selector(sel)
                if btn:
                    await btn.click(timeout=4000)
                    await _after_click()
                    return
        except Exception:  # noqa: BLE001
            pass

    async def _scroll_and_collect(self, page) -> list[str]:
        try:
            await page.wait_for_selector('div[role="feed"]', timeout=self.nav_timeout)
        except Exception:  # noqa: BLE001
            return await self._hrefs(page)

        stagnant = 0
        last = 0
        for _ in range(60):
            await page.eval_on_selector(
                'div[role="feed"]', "el => el.scrollTo(0, el.scrollHeight)"
            )
            await page.wait_for_timeout(1500)
            hrefs = await self._hrefs(page)
            if len(hrefs) >= self.max_results:
                break
            if len(hrefs) == last:
                stagnant += 1
                if stagnant >= 3:
                    break
            else:
                stagnant = 0
            last = len(hrefs)
        return await self._hrefs(page)

    async def _hrefs(self, page) -> list[str]:
        anchors = await page.query_selector_all('a[href*="/maps/place/"]')
        out, seen = [], set()
        for a in anchors:
            href = await a.get_attribute("href")
            if href and href not in seen:
                seen.add(href)
                out.append(href)
        return out

    # ── place detail ─────────────────────────────────────────────────────────
    async def parse_place(self, response):
        page = response.meta["playwright_page"]
        try:
            await page.wait_for_timeout(800)
            item = await self._extract_place(page, response.url)
        finally:
            await page.close()

        if not item or not item.get("name"):
            return
        key = item.get("place_id") or f"{item['name']}|{item.get('address')}"
        if key in self._seen:
            return
        self._seen.add(key)

        if self.follow_website and item.get("website"):
            yield scrapy.Request(
                item["website"],
                callback=self.parse_website,
                errback=self.errback,
                dont_filter=True,
                meta={"item": item, "playwright": False},
            )
        else:
            self._emitted += 1
            yield item

    async def _extract_place(self, page, url) -> dict:
        async def text(sel):
            el = await page.query_selector(sel)
            if not el:
                return None
            # Collapse internal whitespace/newlines (icons render on their own line).
            raw = await el.inner_text()
            return " ".join(raw.split()) or None

        async def attr(sel, name):
            el = await page.query_selector(sel)
            return await el.get_attribute(name) if el else None

        name = await text("h1")
        # data-item-id hooks are among the most stable in the Maps detail panel
        website = await attr('a[data-item-id="authority"]', "href")
        phone_raw = await attr('button[data-item-id^="phone"]', "data-item-id")
        # data-item-id looks like "phone:tel:+49 30 ...": keep just the number.
        phone = None
        if phone_raw:
            phone = phone_raw.split("tel:", 1)[-1].replace("phone:", "").strip() or None
        address = await text('button[data-item-id="address"]')
        category = await text('button[jsaction*="category"]') or await text(".DkEaL")

        rating, reviews = await self._rating(page)
        coords = COORD_BANG_RE.search(url) or COORD_AT_RE.search(url)
        pid = PLACE_ID_RE.search(url)
        opening = await self._opening_hours(page)
        city, country = self._city_country(address)

        return {
            "place_id": pid.group(1) if pid else None,
            "name": name,
            "category": category,
            "website": website,
            "emails": [],
            "phones": [phone] if phone else [],
            "address": address,
            "city": city,
            "country": country,
            "latitude": float(coords.group(1)) if coords else None,
            "longitude": float(coords.group(2)) if coords else None,
            "rating": rating,
            "reviews": reviews,
            "gmaps_url": url,
            "opening_hours": opening,
            "raw": {"name": name, "category": category, "address": address, "url": url},
            "source": "google_maps",
            "keyword": self.keyword,
            "job_id": self.job_id,
        }

    async def _rating(self, page):
        try:
            el = await page.query_selector('div.F7nice')
            if not el:
                return None, None
            txt = (await el.inner_text()).replace("\n", " ")
            m = re.search(r"(\d+[.,]\d+)", txt)
            rating = float(m.group(1).replace(",", ".")) if m else None
            r = re.search(r"([\d,]+)\s*review", txt) or re.search(r"\(([\d,]+)\)", txt)
            reviews = int(r.group(1).replace(",", "")) if r else None
            return rating, reviews
        except Exception:  # noqa: BLE001
            return None, None

    async def _opening_hours(self, page):
        try:
            rows = await page.query_selector_all('table tr, div[aria-label*="Hours"] tr')
            hours = {}
            for row in rows[:7]:
                cells = await row.query_selector_all("td")
                if len(cells) >= 2:
                    day = (await cells[0].inner_text()).strip()
                    val = (await cells[1].inner_text()).strip()
                    if day:
                        hours[day] = val
            return hours or None
        except Exception:  # noqa: BLE001
            return None

    @staticmethod
    def _city_country(address: str | None):
        """Best-effort city/country from a Maps address line.

        Handles both "Street, 10719 Berlin, Germany" and the shorter
        "Street, 10719 Berlin" (no country) forms.
        """
        if not address:
            return None, None
        parts = [p.strip() for p in address.split(",") if p.strip()]
        if not parts:
            return None, None

        country = None
        # A trailing part with letters but no digits is the country.
        if len(parts) >= 2 and any(c.isalpha() for c in parts[-1]) and not any(
            c.isdigit() for c in parts[-1]
        ):
            country = parts[-1]
            parts = parts[:-1]

        city = None
        # Prefer a "<postcode> <city>" part; strip the postcode.
        for part in reversed(parts):
            m = POSTCODE_CITY_RE.match(part)
            if m:
                city = m.group(1).strip()
                break
        if city is None and len(parts) >= 2:
            city = parts[-1]  # fall back to the last non-street segment
        return city, country

    # ── website email enrichment ─────────────────────────────────────────────
    def parse_website(self, response):
        item = response.meta["item"]
        try:
            emails = set(EMAIL_RE.findall(response.text))
            emails |= {
                a.split(":", 1)[1].split("?")[0]
                for a in response.css('a[href^="mailto:"]::attr(href)').getall()
            }
            item["emails"] = sorted(
                e for e in emails if not e.lower().endswith((".png", ".jpg", ".gif", ".webp"))
            )[:5]
        except Exception:  # noqa: BLE001
            pass
        self._emitted += 1
        yield item

    def errback(self, failure):
        self.logger.warning("request failed: %s", failure.value)
