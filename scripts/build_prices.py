"""Build a single London 16:00-to-16:00 day of consumer prices."""
import argparse
import csv
import json
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo


def build_prices(data: dict, day: date, output: Path) -> None:
    london = ZoneInfo("Europe/London")
    start = datetime.combine(day, time(16), london).astimezone(timezone.utc)
    end = datetime.combine(day + timedelta(days=1), time(16), london).astimezone(timezone.utc)
    step = timedelta(minutes=30)
    if end - start != 48 * step:
        raise ValueError("day crosses a daylight-saving transition")
    slots = {}
    for record in data["results"]:
        begin = datetime.fromisoformat(record["valid_from"].replace("Z", "+00:00"))
        finish = datetime.fromisoformat(record["valid_to"].replace("Z", "+00:00"))
        if begin.tzinfo is None or finish.tzinfo is None:
            raise ValueError("timestamps must have timezones")
        begin, finish = begin.astimezone(timezone.utc), finish.astimezone(timezone.utc)
        if start <= begin < end:
            if begin in slots or finish != begin + step or (begin - start) % step:
                raise ValueError("duplicate or invalid interval")
            price = Decimal(str(record["value_inc_vat"])) / 100
            if not price.is_finite():
                raise ValueError("non-finite price")
            slots[begin] = price
    if set(slots) != {start + i * step for i in range(48)}:
        raise ValueError("missing intervals")
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["day_id", "slot", "price_gbp_per_kwh"])
        writer.writerows((day.isoformat(), i, str(slots[start + i * step])) for i in range(48))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cache", type=Path)
    parser.add_argument("day", type=date.fromisoformat)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build_prices(json.loads(args.cache.read_text(encoding="utf-8")), args.day, args.output)


if __name__ == "__main__":
    main()
