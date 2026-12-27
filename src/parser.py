from urllib.parse import urljoin, urlsplit, urlunsplit
from bs4 import BeautifulSoup

from .config import CONFIG, FIELDS


def clean_url(base_url, href):
    """Resolve links; reject non-HTTP(S), credentials and other hosts."""
    try:
        base = urlsplit(base_url)
        target = urlsplit(urljoin(base_url, href))
        if (target.scheme not in ("http", "https") or not target.hostname
                or target.hostname != base.hostname or target.username is not None
                or target.password is not None):
            return None
        return urlunsplit((target.scheme, target.netloc, target.path, target.query, ""))
    except ValueError:
        return None


def parse_products(html, base_url, config=CONFIG):
    soup = BeautifulSoup(html, "html.parser")
    products = []
    for card in soup.select(config.product_selector):
        name = card.select_one(config.name_selector)
        link = card.find("a", href=True)
        if not name or not link:
            continue
        title = name.get_text(" ", strip=True)
        url = clean_url(base_url, link["href"])
        if not title or not url:
            continue
        price = card.select_one(config.price_selector)
        # Preserve the displayed price text; do not guess currency or sale price.
        products.append({"name": title, "price": price.get_text(" ", strip=True) if price else "", "url": url})
    return products


def parse_links(html, base_url):
    soup = BeautifulSoup(html, "html.parser")
    results = []
    for link in soup.find_all("a", href=True):
        text = link.get_text(" ", strip=True)
        url = clean_url(base_url, link["href"])
        if not url or not text:
            continue
        path = urlsplit(url).path
        if any(segment in path for segment in ("/t/", "/w/", "/men", "/women")):
            results.append({"text": text, "url": url})
    return results


def parse_transactions(html, config=CONFIG):
    soup = BeautifulSoup(html, "html.parser")
    table = soup.select_one(config.table_selector)
    if not table:
        return []
    records = []
    fields = FIELDS["transactions"]
    for row in table.select(config.row_selector):
        cells = row.select(config.cell_selector)
        if len(cells) != len(fields):
            continue
        record = dict(zip(fields, (cell.get_text(" ", strip=True) for cell in cells)))
        if record["tx_hash"]:
            records.append(record)
    return records
