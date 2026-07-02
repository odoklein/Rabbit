import json
from datetime import datetime, timezone
from types import SimpleNamespace

from app.services import exporter


def _company(**kw):
    base = dict(
        id=1, name="Blue Bottle", category="Coffee shop",
        website="https://bluebottle.example", emails=["hi@bb.example"],
        phones=["+1 555 0100"], address="1 Main St", city="Berlin",
        country="Germany", rating=4.6, reviews=1200, latitude=52.5, longitude=13.4,
        source="google_maps", keyword="coffee",
        gmaps_url="https://maps.google/x",
        first_seen=datetime(2026, 7, 1, tzinfo=timezone.utc),
        last_seen=datetime(2026, 7, 1, tzinfo=timezone.utc),
    )
    base.update(kw)
    return SimpleNamespace(**base)


def test_csv_has_header_and_row():
    data, media = exporter.render("csv", [_company()])
    text = data.decode()
    assert media == "text/csv"
    assert "name" in text.splitlines()[0]
    assert "Blue Bottle" in text
    assert "hi@bb.example" in text  # emails joined


def test_json_roundtrips():
    data, media = exporter.render("json", [_company()])
    assert media == "application/json"
    parsed = json.loads(data)
    assert parsed[0]["name"] == "Blue Bottle"
    assert parsed[0]["phones"] == "+1 555 0100"


def test_xlsx_is_zip_container():
    data, media = exporter.render("xlsx", [_company()])
    assert "spreadsheetml" in media
    assert data[:2] == b"PK"  # xlsx is a zip


def test_unknown_format_raises():
    try:
        exporter.render("pdf", [])
        assert False, "expected ValueError"
    except ValueError:
        pass
