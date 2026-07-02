"""Unit tests for the scraper's pure parsing helpers (no Playwright needed).

Run inside the scraper venv:  cd /opt/rabbit/scraper && python -m pytest
"""
from rabbit_scraper.middlewares import _playwright_proxy, _socs_cookie
from rabbit_scraper.spiders.gmaps import (
    COORD_AT_RE,
    COORD_BANG_RE,
    EMAIL_RE,
    PLACE_ID_RE,
    GmapsSpider,
)


def test_coord_at_extraction():
    url = "https://www.google.com/maps/place/Cafe/@52.5163,13.3777,17z/data=!3m1"
    m = COORD_AT_RE.search(url)
    assert m and float(m.group(1)) == 52.5163 and float(m.group(2)) == 13.3777


def test_coord_bang_extraction():
    # Place-detail URLs encode the place's own coords as !3d<lat>!4d<lng>.
    url = "https://www.google.com/maps/place/x/data=!4m7!3d52.501485!4d13.325293!16s"
    m = COORD_BANG_RE.search(url)
    assert m and float(m.group(1)) == 52.501485 and float(m.group(2)) == 13.325293


def test_place_id_extraction():
    url = "https://maps.google.com/maps/place/x/data=!1s0x47a851c655f20989:0xabcdef123"
    m = PLACE_ID_RE.search(url)
    assert m and m.group(1) == "0x47a851c655f20989:0xabcdef123"


def test_email_regex():
    html = 'contact us at Hello@Example.COM or sales@shop.example.co.uk'
    found = set(EMAIL_RE.findall(html))
    assert "Hello@Example.COM" in found
    assert "sales@shop.example.co.uk" in found


def test_city_country_with_country():
    city, country = GmapsSpider._city_country("1 Main St, 10115 Berlin, Germany")
    assert country == "Germany"
    assert city == "Berlin"


def test_city_country_no_country():
    # Short form (no country) — postcode is stripped, no bogus country.
    city, country = GmapsSpider._city_country("Uhlandstr. 173, 10719 Berlin-Charlottenburg")
    assert country is None
    assert city == "Berlin-Charlottenburg"


def test_socs_cookie_shape():
    c = _socs_cookie()
    assert c["name"] == "SOCS" and c["domain"] == ".google.com" and c["value"]


def test_playwright_proxy_with_auth():
    cfg = _playwright_proxy("http://user:pass@gw.example:8000")
    assert cfg["server"] == "http://gw.example:8000"
    assert cfg["username"] == "user" and cfg["password"] == "pass"


def test_playwright_proxy_no_auth():
    cfg = _playwright_proxy("http://gw.example:3128")
    assert cfg == {"server": "http://gw.example:3128"}
