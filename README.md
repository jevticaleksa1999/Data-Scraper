# Data Scraper

A Python CLI project demonstrating web data extraction, HTML parsing, structured exports and basic data-quality analysis. It combines the original product/link scraper and the modular transaction-table scraper into one workflow.

## Features

- Product extraction: title, displayed price and product URL from HTML cards.
- Category/product link extraction using path filters adapted from the original Nike example.
- Tabular transaction extraction with configurable CSS selectors.
- Relative URL resolution, same-host link filtering, deduplication and handling of missing fields.
- CSV and JSON export; potentially formula-like CSV fields are prefixed for spreadsheet safety (JSON preserves the original text).
- Basic pandas summaries: counts, missing prices and most frequent transaction senders.
- Fully offline demo using fictional HTML fixtures; no website access is needed.
- Optional public-page retrieval with timeouts, a bounded page count, request delays, response size limits, robots.txt checks and refusal of redirects.

## Technology stack

Python 3.14 (tested), Requests 2.32, Beautiful Soup 4.14, pandas 2.3 and unittest.

## Run locally

From the repository root on Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py
```

The default command reads the bundled fictional catalog and exports three unique products to `data/products.csv` and `data/products.json`.

Example console summary:

```json
{
  "records": 3,
  "with_price": 2,
  "missing_price": 1
}
```

Other offline modes:

```powershell
.venv\Scripts\python.exe main.py --mode links
.venv\Scripts\python.exe main.py --mode transactions
.venv\Scripts\python.exe main.py --help
```

Use `--html` to parse a saved HTML file and `--base-url` to resolve relative URLs. Change selectors in `src/config.py` when adapting to a different page. Use `--output-dir` to choose an export folder.

## Optional live retrieval

Live requests occur only when an explicit `--url` is supplied. Use this option only on public pages you are authorized to retrieve. Review the site's terms and robots.txt and keep request volume low. Do not bypass authentication, anti-bot protections or other access controls. The program stops on denied, redirected, failed or empty pages rather than exporting partial results from a failed retrieval batch.

A URL containing `{page}` can be combined with `--pages` (maximum 10) to demonstrate pagination on a permitted site. The selectors are not universal, and JavaScript-rendered content is not executed by Requests.

The original project experimented with Nike category pages. This version is not affiliated with Nike and **has not been tested against the current Nike website**. The fictional fixtures do not contain copied product data. The historical CSV outputs from the original project are not included because their displayed currency was ambiguous and their data is not current.

## Project structure

```text
main.py                 Command-line entry point
src/
  config.py             Selectors, fields and network limits
  http_client.py        Bounded HTTP retrieval
  parser.py             Product, link and table parsing
  scraper.py            Pagination and deduplication
  storage.py            CSV/JSON export
  analyze.py            pandas summaries
examples/               Fictional demo HTML
tests/test_scraper.py   Parser, export, CLI and mocked network tests
data/                   Local generated outputs (Git-ignored)
requirements.txt        Dependencies
```

## Tests

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Tests use local fixtures and mocks, not live website requests. Displayed prices are kept as raw text; no currency conversion or cross-currency totals are inferred.

## Author

Aleksa Jevtic — Bachelor of Information Technology.
