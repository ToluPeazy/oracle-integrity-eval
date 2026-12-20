import csv
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from scripts.build_prices import build_prices


def test_recorded_prices_are_ordered_vat_inclusive_gbp(tmp_path):
    fixture = Path(__file__).parent / 'fixtures' / 'agile_recording.json'
    output = tmp_path / 'prices.csv'
    build_prices(json.loads(fixture.read_text(encoding='utf-8')), date(2023, 3, 22), output)
    with output.open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    pence = ('33.6 35.797335 35.797335 35.797335 35.797335 35.797335 30.24 25.368 '
             '26.733 20.979 24.549 19.614 24.192 15.456 17.598 10.773 '
             '13.44 15.54 13.44 9.45 10.668 8.61 10.2795 8.526 '
             '10.584 11.676 12.642 15.771 14.07 25.263 21.966 26.943 '
             '26.04 25.557 21.672 18.9 19.32 17.388 16.8 16.086 '
             '17.745 17.64 19.131 19.425 21.5565 19.74 18.144 23.1').split()
    assert [int(row['slot']) for row in rows] == list(range(48))
    assert {row['day_id'] for row in rows} == {'2023-03-22'}
    assert [Decimal(row['price_gbp_per_kwh']) for row in rows] == [Decimal(x) / 100 for x in pence]
