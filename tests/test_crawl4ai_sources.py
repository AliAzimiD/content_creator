from types import SimpleNamespace

from content_creator_agent.application.research_service import sources


class FakeBrowserConfig:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


class FakeCrawlerRunConfig:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


class FakeCacheMode:
    BYPASS = "bypass"


class FakeAsyncWebCrawler:
    def __init__(self, **kwargs):
        self.kwargs = kwargs

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def arun(self, url, config=None):
        return SimpleNamespace(
            success=True,
            metadata={"title": "Example title"},
            markdown="# Example\n\nUseful extracted markdown.",
        )


def test_fetch_competitor_page_with_crawl4ai_uses_markdown(monkeypatch):
    fake_module = SimpleNamespace(
        AsyncWebCrawler=FakeAsyncWebCrawler,
        BrowserConfig=FakeBrowserConfig,
        CrawlerRunConfig=FakeCrawlerRunConfig,
        CacheMode=FakeCacheMode,
    )

    monkeypatch.setitem(__import__("sys").modules, "crawl4ai", fake_module)

    page = sources.fetch_competitor_page_with_crawl4ai("https://example.com")

    assert page.source == "crawl4ai"
    assert page.title == "Example title"
    assert "Useful extracted markdown" in page.text


def test_fetch_competitor_page_with_crawl4ai_reports_unavailable(monkeypatch):
    monkeypatch.delitem(__import__("sys").modules, "crawl4ai", raising=False)

    page = sources.fetch_competitor_page_with_crawl4ai("https://example.com")

    assert page.source in {"crawl4ai_unavailable", "crawl4ai_error:ModuleNotFoundError"}
