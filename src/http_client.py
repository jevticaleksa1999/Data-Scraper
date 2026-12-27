"""Explicit, bounded GET-only retrieval for authorized public pages."""
import time
from urllib.parse import urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

import requests
from .config import CONFIG

USER_AGENT = "DataScraperPortfolio/1.0"


def validated_url(url):
    parts = urlsplit(url)
    if (parts.scheme not in ("http", "https") or not parts.hostname
            or parts.username is not None or parts.password is not None or parts.fragment):
        raise ValueError("Use an HTTP(S) URL without credentials or fragment.")
    return parts


class HttpClient:
    def __init__(self, config=CONFIG):
        self.config = config
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self.robots = {}
        self.last_request = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.session.close()

    def _get(self, url, allow_missing=False, delay=None):
        validated_url(url)
        delay = self.config.delay if delay is None else delay
        if self.last_request is not None:
            time.sleep(max(0, delay - (time.monotonic() - self.last_request)))
        self.last_request = time.monotonic()
        with self.session.get(url, timeout=self.config.timeout, stream=True, allow_redirects=False) as response:
            if allow_missing and response.status_code == 404:
                return None
            if 300 <= response.status_code < 400:
                raise RuntimeError("Redirect refused; use the authorized final URL directly.")
            response.raise_for_status()
            chunks = bytearray()
            for chunk in response.iter_content(65536):
                chunks.extend(chunk)
                if len(chunks) > self.config.max_bytes:
                    raise RuntimeError("Response exceeds size limit.")
            return bytes(chunks).decode(response.encoding or "utf-8", errors="replace")

    def get(self, url):
        parts = validated_url(url)
        origin = urlunsplit((parts.scheme, parts.netloc, "", "", ""))
        if origin not in self.robots:
            content = self._get(origin + "/robots.txt", allow_missing=True)
            rules = RobotFileParser()
            rules.parse(content.splitlines() if content is not None else ["User-agent: *", "Disallow:"])
            self.robots[origin] = rules
        rules = self.robots[origin]
        if not rules.can_fetch(USER_AGENT, url):
            raise RuntimeError("robots.txt does not permit this request.")
        delay = max(self.config.delay, rules.crawl_delay(USER_AGENT) or 0)
        rate = rules.request_rate(USER_AGENT)
        if rate and rate.requests > 0:
            delay = max(delay, rate.seconds / rate.requests)
        return self._get(url, delay=delay)
