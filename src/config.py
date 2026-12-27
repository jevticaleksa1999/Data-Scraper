from dataclasses import dataclass

FIELDS = {
    "products": ("name", "price", "url"),
    "links": ("text", "url"),
    "transactions": ("tx_hash", "from_address", "to_address", "value", "timestamp"),
}


@dataclass(frozen=True)
class ScraperConfig:
    product_selector: str = "div.product-card"
    name_selector: str = ".product-card__title, h3"
    price_selector: str = ".product-price, .product-card__price"
    table_selector: str = "table"
    row_selector: str = "tbody tr"
    cell_selector: str = "td"
    timeout: float = 15
    delay: float = 2
    max_pages: int = 10
    max_bytes: int = 5_000_000


CONFIG = ScraperConfig()
