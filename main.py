"""Portfolio CLI: offline examples by default, authorized HTTP only on request."""
import argparse
import json
from pathlib import Path

import requests

from src.config import CONFIG, FIELDS
from src.http_client import HttpClient
from src.scraper import Scraper, deduplicate, parse_page
from src.storage import export_records
from src.analyze import summarize

ROOT = Path(__file__).resolve().parent


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=FIELDS, default="products")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--html", type=Path, help="Parse a saved HTML file.")
    source.add_argument("--url", help="Authorized public URL; optional {page} placeholder.")
    parser.add_argument("--base-url", default="https://example.test/",
                        help="Resolve relative links in local HTML.")
    parser.add_argument("--pages", type=int, default=1)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data")
    args = parser.parse_args(argv)
    try:
        if args.url:
            with HttpClient() as client:
                records = Scraper(client).scrape(args.url, args.mode, args.pages)
        else:
            if args.pages != 1:
                raise ValueError("--pages is only available with --url.")
            path = args.html or ROOT / "examples" / ("transactions.html" if args.mode == "transactions" else "catalog.html")
            if path.stat().st_size > CONFIG.max_bytes:
                raise ValueError("HTML file exceeds the size limit.")
            records = deduplicate(parse_page(path.read_text(encoding="utf-8"), args.mode, args.base_url), args.mode)
        if not records:
            raise RuntimeError("No matching records; check the HTML and selectors. No output overwritten.")
        csv_path, json_path = export_records(records, args.mode, args.output_dir)
        print(json.dumps(summarize(records, args.mode), indent=2, ensure_ascii=True))
        print(f"CSV: {csv_path}\nJSON: {json_path}")
        return 0
    except (OSError, ValueError, RuntimeError, requests.RequestException) as error:
        print(f"Error: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
