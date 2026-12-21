import json
from datetime import date
from pathlib import Path

import pytest

from scripts.build_prices import build_prices
from scripts.fetch_agile import fetch_pages

FIXTURE = Path(__file__).parent / "fixtures" / "agile_recording.json"


def test_recording_builds_sorted_csv(tmp_path):
    output = tmp_path / "prices.csv"
    build_prices(json.loads(FIXTURE.read_text()), date(2023, 3, 22), output)
    lines = output.read_text().splitlines()
    assert lines[0] == "day_id,slot,price_gbp_per_kwh"
    assert len(lines) == 49
    assert lines[1].startswith("2023-03-22,0,")
    assert lines[-1].startswith("2023-03-22,47,")


def test_dst_and_missing_intervals_rejected(tmp_path):
    data = json.loads(FIXTURE.read_text())
    with pytest.raises(ValueError):
        build_prices(data, date(2023, 3, 25), tmp_path / "dst.csv")
    data["results"].pop()
    with pytest.raises(ValueError):
        build_prices(data, date(2023, 3, 22), tmp_path / "missing.csv")


def test_pagination_cycle_rejected():
    def read(url):
        return {"results": [], "next": url}
    with pytest.raises(ValueError):
        fetch_pages("https://example.com/page", read)

@pytest.mark.parametrize("day", [date(2023, 3, 25), date(2023, 10, 28)])
def test_both_clock_changes_rejected(day, tmp_path):
    with pytest.raises(ValueError, match="daylight-saving"):
        build_prices({"results": []}, day, tmp_path / "prices.csv")


@pytest.mark.parametrize("day", [date(2023, 1, 15), date(2023, 7, 15)])
def test_ordinary_seasons(day, tmp_path):
    from datetime import datetime, time, timedelta, timezone
    from zoneinfo import ZoneInfo
    start = datetime.combine(day, time(16), ZoneInfo("Europe/London")).astimezone(timezone.utc)
    results = [{"valid_from": (start + i * timedelta(minutes=30)).isoformat(),
                "valid_to": (start + (i + 1) * timedelta(minutes=30)).isoformat(),
                "value_inc_vat": 20} for i in range(48)]
    build_prices({"results": results}, day, tmp_path / "prices.csv")
    assert len((tmp_path / "prices.csv").read_text().splitlines()) == 49


def test_unsafe_next_and_duplicate_intervals(tmp_path):
    with pytest.raises(ValueError, match="unsafe"):
        fetch_pages("https://example.com/first", lambda url: {"results": [], "next": "https://other.example/page"})
    data = json.loads(FIXTURE.read_text())
    data["results"].append(data["results"][0])
    with pytest.raises(ValueError, match="duplicate"):
        build_prices(data, date(2023, 3, 22), tmp_path / "prices.csv")


def test_documented_hashes_and_fetch_example(tmp_path):
    import hashlib
    import re

    readme = (Path(__file__).resolve().parents[1] / "data" / "raw" / "README.md").read_text(encoding="utf-8")
    fixture_hash = hashlib.sha256(FIXTURE.read_bytes()).hexdigest()
    output = tmp_path / "prices.csv"
    build_prices(json.loads(FIXTURE.read_text(encoding="utf-8")), date(2023, 3, 22), output)
    csv_hash = hashlib.sha256(output.read_bytes()).hexdigest()
    assert fixture_hash in readme
    assert csv_hash in readme
    assert re.search(r'python scripts/fetch_agile.py "https://[^"\n]+" data/raw/agile-cache.json', readme)
    assert "python scripts/build_prices.py data/raw/agile-cache.json 2023-03-22 data/raw/prices.csv" in readme


def test_two_page_fetch_round_trip(tmp_path):
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))["results"]
    pages = {
        "https://example.com/first": {"results": data[:24], "next": "https://example.com/second"},
        "https://example.com/second": {"results": data[24:], "next": None},
    }
    cache = fetch_pages("https://example.com/first", pages.__getitem__)
    assert cache["results"] == data
    cache_file = tmp_path / "cache.json"
    cache_file.write_text(json.dumps(cache), encoding="utf-8")
    output = tmp_path / "prices.csv"
    build_prices(json.loads(cache_file.read_text(encoding="utf-8")), date(2023, 3, 22), output)
    assert len(output.read_text().splitlines()) == 49
