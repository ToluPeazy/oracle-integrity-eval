"""Fetch paginated Octopus price records into a JSON cache."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen


def read_page(url: str) -> dict:
    with urlopen(url, timeout=30) as response:
        return json.load(response)


def fetch_pages(url: str, read=read_page) -> dict:
    seen = set()
    results = []
    origin = urlparse(url)
    while url:
        parsed = urlparse(url)
        if url in seen or len(seen) >= 10000:
            raise ValueError("pagination cycle or page limit")
        if parsed.scheme != "https" or parsed.netloc != origin.netloc:
            raise ValueError("unsafe pagination URL")
        seen.add(url)
        page = read(url)
        results.extend(page["results"])
        url = page.get("next")
    return {"results": results}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(fetch_pages(args.url), indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
