from __future__ import annotations

import asyncio
import re
import socket
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from content_creator_agent.config import settings
from content_creator_agent.domain.models import CompetitorPage


class _ReadableHtmlParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self._in_title = False
        self._skip_depth = 0
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "title":
            self._in_title = True
        if tag in {"script", "style", "noscript", "svg"}:
            self._skip_depth += 1
        if tag in {"h1", "h2", "h3", "p", "li"}:
            self._chunks.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if tag in {"script", "style", "noscript", "svg"} and self._skip_depth:
            self._skip_depth -= 1
        if tag in {"h1", "h2", "h3", "p", "li"}:
            self._chunks.append(" ")

    def handle_data(self, data: str) -> None:
        text = re.sub(r"\s+", " ", data.strip())
        if not text:
            return
        if self._in_title:
            self.title = f"{self.title} {text}".strip()
        elif self._skip_depth == 0:
            self._chunks.append(text)

    @property
    def text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self._chunks)).strip()


def fetch_competitor_page(url: str, timeout_seconds: int = 8, use_crawl4ai: bool | None = None) -> CompetitorPage:
    should_use_crawl4ai = settings.content_agent_use_crawl4ai if use_crawl4ai is None else use_crawl4ai
    if should_use_crawl4ai:
        page = fetch_competitor_page_with_crawl4ai(url=url, timeout_seconds=timeout_seconds)
        if page.source == "crawl4ai" and page.text:
            return page
    return fetch_competitor_page_with_lightweight_html(url=url, timeout_seconds=timeout_seconds)


def fetch_competitor_page_with_lightweight_html(url: str, timeout_seconds: int = 8) -> CompetitorPage:
    socket.setdefaulttimeout(timeout_seconds)
    request = Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            content_type = response.headers.get("Content-Type", "")
            if "html" not in content_type:
                return CompetitorPage(url=url, title="", text="", source=f"unsupported:{content_type}")
            raw_html = response.read(500_000).decode("utf-8", errors="replace")
    except (HTTPError, URLError, TimeoutError, ValueError, OSError) as exc:
        return CompetitorPage(url=url, title="", text="", source=f"fetch_error:{type(exc).__name__}")

    parser = _ReadableHtmlParser()
    parser.feed(raw_html)
    return CompetitorPage(url=url, title=parser.title, text=parser.text[:20_000], source="fetched")


def fetch_competitor_page_with_crawl4ai(url: str, timeout_seconds: int = 12) -> CompetitorPage:
    try:
        return _run_crawl4ai_in_thread(url=url, timeout_seconds=timeout_seconds)
    except ImportError:
        return CompetitorPage(url=url, title="", text="", source="crawl4ai_unavailable")
    except Exception as exc:
        return CompetitorPage(url=url, title="", text="", source=f"crawl4ai_error:{type(exc).__name__}")


def _run_crawl4ai_in_thread(url: str, timeout_seconds: int) -> CompetitorPage:
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(lambda: asyncio.run(_crawl4ai_fetch(url=url, timeout_seconds=timeout_seconds)))
        return future.result(timeout=timeout_seconds + 5)


async def _crawl4ai_fetch(url: str, timeout_seconds: int) -> CompetitorPage:
    crawl4ai_module = __import__("crawl4ai", fromlist=["AsyncWebCrawler"])
    async_web_crawler = getattr(crawl4ai_module, "AsyncWebCrawler")
    browser_config = getattr(crawl4ai_module, "BrowserConfig", None)
    crawler_run_config = getattr(crawl4ai_module, "CrawlerRunConfig", None)
    cache_mode = getattr(crawl4ai_module, "CacheMode", None)

    crawler_kwargs: dict[str, Any] = {}
    if browser_config is not None:
        crawler_kwargs["config"] = browser_config(headless=True)

    run_config = None
    if crawler_run_config is not None and cache_mode is not None:
        run_config = crawler_run_config(cache_mode=cache_mode.BYPASS, page_timeout=timeout_seconds * 1000)

    async with async_web_crawler(**crawler_kwargs) as crawler:
        if run_config is not None:
            result = await crawler.arun(url=url, config=run_config)
        else:
            result = await crawler.arun(url=url)

    success = bool(getattr(result, "success", True))
    if not success:
        error_message = getattr(result, "error_message", "") or "crawl_failed"
        return CompetitorPage(url=url, title="", text="", source=f"crawl4ai_error:{error_message[:80]}")

    title = str(getattr(result, "metadata", {}).get("title", "") if getattr(result, "metadata", None) else "")
    markdown = _extract_crawl4ai_markdown(result)
    return CompetitorPage(url=url, title=title, text=markdown[:30_000], source="crawl4ai")


def _extract_crawl4ai_markdown(result: Any) -> str:
    for attribute in ("fit_markdown", "markdown"):
        value = getattr(result, attribute, "")
        if isinstance(value, str) and value.strip():
            return value.strip()
        if hasattr(value, "fit_markdown") and value.fit_markdown:
            return str(value.fit_markdown).strip()
        if hasattr(value, "raw_markdown") and value.raw_markdown:
            return str(value.raw_markdown).strip()
    cleaned_html = getattr(result, "cleaned_html", "")
    if isinstance(cleaned_html, str) and cleaned_html.strip():
        parser = _ReadableHtmlParser()
        parser.feed(cleaned_html)
        return parser.text
    return ""
