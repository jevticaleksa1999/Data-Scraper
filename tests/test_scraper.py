import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from main import main
from src.analyze import summarize
from src.config import ScraperConfig
from src.http_client import HttpClient, validated_url
from src.parser import clean_url, parse_links, parse_products, parse_transactions
from src.scraper import Scraper, deduplicate
from src.storage import csv_safe, export_records

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://example.test/"
CATALOG = (ROOT / "examples/catalog.html").read_text(encoding="utf-8")
TRANSACTIONS = (ROOT / "examples/transactions.html").read_text(encoding="utf-8")


class ParserTests(unittest.TestCase):
    def test_product_fields(self):
        record = parse_products(CATALOG, BASE)[0]
        self.assertEqual(record["name"], "Trail Runner")
        self.assertEqual(record["price"], "€79.90")
        self.assertEqual(record["url"], BASE + "t/trail-runner")

    def test_missing_price(self):
        self.assertEqual(parse_products(CATALOG, BASE)[2]["price"], "")

    def test_deduplication(self):
        self.assertEqual(len(deduplicate(parse_products(CATALOG, BASE), "products")), 3)

    def test_external_and_unsafe_links(self):
        for href in ("javascript:alert(1)", "mailto:person@example.test", "https://other.test/t/x",
                     "//other.test/t/x", "https://user@example.test/t/x"):
            self.assertIsNone(clean_url(BASE, href))

    def test_relative_links(self):
        self.assertEqual(clean_url(BASE + "w/catalog", "../t/shoe#details"), BASE + "t/shoe")

    def test_link_filter(self):
        links = parse_links(CATALOG + '<a href="/contact">Contact</a>', BASE)
        self.assertNotIn("Contact", [item["text"] for item in links])
        self.assertIn("Running collection", [item["text"] for item in links])

    def test_malformed_product(self):
        self.assertEqual(parse_products('<div class="product-card"><h3>Missing link</h3></div>', BASE), [])

    def test_table(self):
        self.assertEqual(len(parse_transactions(TRANSACTIONS)), 3)

    def test_malformed_table(self):
        self.assertEqual(parse_transactions("<table><tbody><tr><td>short</td></tr></tbody></table>"), [])

    def test_empty_table(self):
        self.assertEqual(parse_transactions("<p>No table</p>"), [])

    def test_custom_selector(self):
        html = '<article><h2>Demo</h2><a href="/t/demo">Link</a><span class="cost">10 units</span></article>'
        config = ScraperConfig(product_selector="article", name_selector="h2", price_selector=".cost")
        self.assertEqual(parse_products(html, BASE, config)[0]["price"], "10 units")


class ExportTests(unittest.TestCase):
    def test_csv_formula_guard(self):
        for value in ("=1+1", "+1", "  -1", "@SUM(1)", "\ttext"):
            self.assertTrue(csv_safe(value).startswith("'"))

    def test_export(self):
        records = [{"name": "=1+1", "price": "", "url": BASE + "t/demo"}]
        with tempfile.TemporaryDirectory() as tmp:
            csv_path, json_path = export_records(records, "products", tmp)
            with csv_path.open(encoding="utf-8", newline="") as handle:
                self.assertEqual(next(csv.DictReader(handle))["name"], "'=1+1")
            self.assertEqual(json.loads(json_path.read_text(encoding="utf-8")), records)

    def test_empty_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                export_records([], "products", tmp)
            self.assertFalse((Path(tmp) / "products.csv").exists())

    def test_product_summary(self):
        records = deduplicate(parse_products(CATALOG, BASE), "products")
        self.assertEqual(summarize(records, "products"), {"records": 3, "with_price": 2, "missing_price": 1})

    def test_transaction_summary(self):
        self.assertEqual(summarize(parse_transactions(TRANSACTIONS), "transactions")["top_senders"]["sender-A"], 2)


class NetworkTests(unittest.TestCase):
    def test_invalid_url(self):
        for url in ("file:///tmp/test", "https://user:pass@example.test", "https://example.test/#fragment"):
            with self.assertRaises(ValueError):
                validated_url(url)

    def test_robots_denied(self):
        with HttpClient() as client:
            with patch.object(client, "_get", return_value="User-agent: *\nDisallow: /private") as get:
                with self.assertRaisesRegex(RuntimeError, "robots.txt"):
                    client.get(BASE + "private")
                self.assertEqual(get.call_count, 1)

    def test_robots_allowed(self):
        with HttpClient() as client:
            with patch.object(client, "_get", side_effect=["User-agent: *\nDisallow:", CATALOG]) as get:
                self.assertEqual(client.get(BASE + "w/demo"), CATALOG)
                self.assertEqual(get.call_count, 2)

    def test_pagination_and_deduplication(self):
        client = Mock()
        client.get.return_value = CATALOG
        result = Scraper(client).scrape(BASE + "w/shoes?page={page}", "products", 2)
        self.assertEqual(client.get.call_count, 2)
        self.assertEqual(len(result), 3)

    def test_missing_page_template(self):
        client = Mock()
        with self.assertRaises(ValueError):
            Scraper(client).scrape(BASE, "products", 2)
        client.get.assert_not_called()

    def test_empty_page_aborts(self):
        client = Mock()
        client.get.side_effect = [CATALOG, "<p>Empty</p>"]
        with self.assertRaises(RuntimeError):
            Scraper(client).scrape(BASE + "?page={page}", "products", 2)

    def test_redirect_refused(self):
        with HttpClient() as client:
            response = Mock(status_code=302)
            with patch.object(client.session, "get") as get:
                get.return_value.__enter__.return_value = response
                with self.assertRaisesRegex(RuntimeError, "Redirect refused"):
                    client._get(BASE)


class CLITests(unittest.TestCase):
    def test_all_offline_modes(self):
        with tempfile.TemporaryDirectory() as tmp, patch("main.HttpClient") as client:
            for mode in ("products", "links", "transactions"):
                self.assertEqual(main(["--mode", mode, "--output-dir", tmp]), 0)
                self.assertTrue((Path(tmp) / f"{mode}.json").exists())
            client.assert_not_called()

    def test_empty_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "products.csv").write_text("existing")
            html = root / "empty.html"
            html.write_text("<p>Empty</p>")
            self.assertEqual(main(["--html", str(html), "--output-dir", tmp]), 1)
            self.assertEqual((root / "products.csv").read_text(), "existing")


if __name__ == "__main__":
    unittest.main()
