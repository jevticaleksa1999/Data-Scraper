from .config import CONFIG
from .parser import parse_links, parse_products, parse_transactions


def parse_page(html, mode, base_url, config=CONFIG):
    if mode == "products":
        return parse_products(html, base_url, config)
    if mode == "links":
        return parse_links(html, base_url)
    if mode == "transactions":
        return parse_transactions(html, config)
    raise ValueError("Unsupported extraction mode.")


def deduplicate(records, mode):
    key_field = "tx_hash" if mode == "transactions" else "url"
    found = set()
    unique = []
    for record in records:
        key = record[key_field]
        if key not in found:
            found.add(key)
            unique.append(record)
    return unique


class Scraper:
    def __init__(self, http_client, config=CONFIG):
        self.client = http_client
        self.config = config

    def scrape(self, url, mode, pages=1):
        if not 1 <= pages <= self.config.max_pages:
            raise ValueError(f"Pages must be between 1 and {self.config.max_pages}.")
        if pages > 1 and "{page}" not in url:
            raise ValueError("For pagination, include {page} in the URL.")
        records = []
        for page in range(1, pages + 1):
            target = url.replace("{page}", str(page))
            page_records = parse_page(self.client.get(target), mode, target, self.config)
            if not page_records:
                raise RuntimeError(f"No matching records on page {page}; output not overwritten.")
            records.extend(page_records)
        return deduplicate(records, mode)
