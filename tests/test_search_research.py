from content_creator_agent.application.search_service.search_research import discover_competitor_urls, research_with_search
from content_creator_agent.domain.models import SearchResult


class FakeSearchProvider:
    def search(self, query: str, *, max_results: int = 10, market: str = "US", language: str = "en") -> list[SearchResult]:
        return [
            SearchResult(
                title="AI sales tools for founders",
                url="https://example.com/ai-sales-tools",
                snippet="Lead scoring and CRM automation for founders.",
                rank=1,
                source="fake",
            ),
            SearchResult(
                title="Lead qualification workflow",
                url="https://example.com/lead-qualification",
                snippet="Templates and automation examples.",
                rank=2,
                source="fake",
            ),
        ][:max_results]


def test_discover_competitor_urls_uses_provider():
    results = discover_competitor_urls(
        "AI lead qualification",
        "founders",
        provider=FakeSearchProvider(),
        max_results=1,
    )

    assert len(results) == 1
    assert results[0].url == "https://example.com/ai-sales-tools"


def test_research_with_search_runs_existing_research_flow():
    search_results, report = research_with_search(
        seed_topic="AI lead qualification",
        audience="founders",
        provider=FakeSearchProvider(),
        fetch_live_pages=False,
    )

    assert search_results
    assert report.keyword_opportunities
    assert report.low_competition_topics
    assert report.limitations
