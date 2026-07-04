from __future__ import annotations

import re
from html import unescape
from html.parser import HTMLParser
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote_plus, unquote, urlencode, urlparse
from urllib.request import Request, urlopen

from content_creator_agent.domain.models import SearchResult


class SearchProvider(Protocol):
    def search(self, query: str, *, max_results: int = 10, market: str = "US", language: str = "en") -> list[SearchResult]:
        ...


class DuckDuckGoHtmlSearchProvider:
    search_url = "https://html.duckduckgo.com/html/"

    def __init__(self, *, timeout_seconds: int = 10) -> None:
        self._timeout_seconds = timeout_seconds

    def search(self, query: str, *, max_results: int = 10, market: str = "US", language: str = "en") -> list[SearchResult]:
        encoded_query = quote_plus(query)
        url = f"{self.search_url}?q={encoded_query}&kl={self._locale(market, language)}"
        request = Request(
            url,
            headers=_browser_headers(language),
        )
        try:
            with urlopen(request, timeout=self._timeout_seconds) as response:
                html = response.read(750_000).decode("utf-8", errors="replace")
        except (HTTPError, URLError, TimeoutError, OSError, ValueError):
            return []
        parser = _DuckDuckGoHtmlParser()
        parser.feed(html)
        return _dedupe_results(parser.results)[:max_results]

    @staticmethod
    def _locale(market: str, language: str) -> str:
        country = (market or "US").lower()
        lang = (language or "en").lower().split("-")[0]
        if country == "us" and lang == "en":
            return "us-en"
        return f"{country}-{lang}"


class YahooHtmlSearchProvider:
    search_url = "https://search.yahoo.com/search"

    def __init__(self, *, timeout_seconds: int = 10) -> None:
        self._timeout_seconds = timeout_seconds

    def search(self, query: str, *, max_results: int = 10, market: str = "US", language: str = "en") -> list[SearchResult]:
        url = f"{self.search_url}?{urlencode({'p': query})}"
        request = Request(url, headers=_browser_headers(language))
        try:
            with urlopen(request, timeout=self._timeout_seconds) as response:
                html = response.read(1_000_000).decode("utf-8", errors="replace")
        except (HTTPError, URLError, TimeoutError, OSError, ValueError):
            return []
        return _dedupe_results(_parse_yahoo_results(html))[:max_results]


class FallbackSearchProvider:
    def __init__(self, providers: list[SearchProvider] | None = None) -> None:
        self._providers = providers or [DuckDuckGoHtmlSearchProvider(), YahooHtmlSearchProvider()]

    def search(self, query: str, *, max_results: int = 10, market: str = "US", language: str = "en") -> list[SearchResult]:
        for provider in self._providers:
            results = provider.search(query, max_results=max_results, market=market, language=language)
            if results:
                return results
        return []


class _DuckDuckGoHtmlParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.results: list[SearchResult] = []
        self._in_result_link = False
        self._in_snippet = False
        self._active_href = ""
        self._active_title_parts: list[str] = []
        self._active_snippet_parts: list[str] = []
        self._last_result_index: int | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        classes = attributes.get("class", "")
        if tag == "a" and "result__a" in classes:
            self._in_result_link = True
            self._active_href = attributes.get("href", "") or ""
            self._active_title_parts = []
        elif tag in {"a", "div"} and "result__snippet" in classes:
            self._in_snippet = True
            self._active_snippet_parts = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._in_result_link:
            title = _clean_text(" ".join(self._active_title_parts))
            url = _resolve_duckduckgo_url(self._active_href)
            if title and url:
                self.results.append(
                    SearchResult(title=title, url=url, snippet="", rank=len(self.results) + 1, source="duckduckgo")
                )
                self._last_result_index = len(self.results) - 1
            self._in_result_link = False
        elif tag in {"a", "div"} and self._in_snippet:
            snippet = _clean_text(" ".join(self._active_snippet_parts))
            if snippet and self._last_result_index is not None:
                result = self.results[self._last_result_index]
                self.results[self._last_result_index] = SearchResult(
                    title=result.title,
                    url=result.url,
                    snippet=snippet,
                    rank=result.rank,
                    source=result.source,
                )
            self._in_snippet = False

    def handle_data(self, data: str) -> None:
        if self._in_result_link:
            self._active_title_parts.append(data)
        elif self._in_snippet:
            self._active_snippet_parts.append(data)


def _resolve_duckduckgo_url(raw_url: str) -> str:
    if not raw_url:
        return ""
    value = unescape(raw_url)
    if value.startswith("//"):
        value = f"https:{value}"
    parsed = urlparse(value)
    query = parse_qs(parsed.query)
    if "uddg" in query and query["uddg"]:
        return unquote(query["uddg"][0])
    return value if parsed.scheme in {"http", "https"} else ""


def _resolve_yahoo_url(raw_url: str) -> str:
    if not raw_url:
        return ""
    value = unescape(raw_url)
    parsed = urlparse(value)
    if parsed.netloc == "r.search.yahoo.com":
        parts = parsed.path.split("/")
        if "RU=" in parts:
            # Defensive fallback for unexpected path splitting; parse below handles normal Yahoo redirects.
            value = unquote(value)
        match = re.search(r"/RU=([^/]+)", value)
        if match:
            return unquote(match.group(1))
    if parsed.scheme in {"http", "https"} and "search.yahoo.com" not in parsed.netloc:
        return value
    return ""


def _parse_yahoo_results(html: str) -> list[SearchResult]:
    results: list[SearchResult] = []
    for match in re.finditer(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html, re.I | re.S):
        raw_url = match.group(1)
        url = _resolve_yahoo_url(raw_url)
        if not url or _is_low_value_yahoo_url(raw_url, url):
            continue
        text = _clean_text(re.sub(r"<.*?>", " ", match.group(2)))
        title = _clean_yahoo_title(text, url)
        if not title:
            continue
        results.append(SearchResult(title=title, url=url, snippet="", rank=len(results) + 1, source="yahoo"))
    return results


def _is_low_value_yahoo_url(raw_url: str, resolved_url: str) -> bool:
    parsed = urlparse(resolved_url)
    if not parsed.netloc:
        return True
    if "/rdclks/" in raw_url:
        return True
    ignored_domains = {
        "yahoo.com",
        "www.yahoo.com",
        "finance.yahoo.com",
        "help.yahoo.com",
        "mail.yahoo.com",
        "sports.yahoo.com",
        "news.yahoo.com",
        "uk.help.yahoo.com",
        "us.mail.yahoo.com",
        "yahoo.uservoice.com",
        "advertising.yahoo.com",
        "guce.yahoo.com",
    }
    netloc = parsed.netloc.lower()
    return netloc in ignored_domains or netloc.endswith(".yahoo.com")


def _clean_yahoo_title(text: str, url: str) -> str:
    if not text:
        return ""
    parsed = urlparse(url)
    domain = parsed.netloc.replace("www.", "")
    title = text
    if domain and domain in title:
        title = title.split(domain, 1)[-1]
    title = re.sub(r"https?://\S+", " ", title)
    title = re.sub(r"\s*[�›»]\s*", " ", title)
    title = _clean_text(title)
    return title[:180]


def _clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", unescape(value)).strip()


def _dedupe_results(results: list[SearchResult]) -> list[SearchResult]:
    seen: set[str] = set()
    deduped: list[SearchResult] = []
    for result in results:
        normalized_url = result.url.rstrip("/")
        if normalized_url in seen:
            continue
        seen.add(normalized_url)
        deduped.append(
            SearchResult(
                title=result.title,
                url=result.url,
                snippet=result.snippet,
                rank=len(deduped) + 1,
                source=result.source,
            )
        )
    return deduped


def _browser_headers(language: str = "en") -> dict[str, str]:
    lang = (language or "en").split("-")[0]
    accept_language = "en-US,en;q=0.9" if lang == "en" else f"{lang},{lang}-{lang.upper()};q=0.9,en;q=0.7"
    return {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": accept_language,
    }
