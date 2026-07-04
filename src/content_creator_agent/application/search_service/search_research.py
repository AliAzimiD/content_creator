from __future__ import annotations

from dataclasses import asdict

from content_creator_agent.application.research_service.researcher_agent import ResearcherAgent
from content_creator_agent.application.search_service.providers import FallbackSearchProvider, SearchProvider
from content_creator_agent.domain.models import ResearchBrief, ResearchReport, SearchResult


def discover_competitor_urls(
    seed_topic: str,
    audience: str,
    *,
    provider: SearchProvider | None = None,
    max_results: int = 10,
    market: str = "US",
    language: str = "en",
) -> list[SearchResult]:
    search_provider = provider or FallbackSearchProvider()
    query = f"{seed_topic} for {audience}"
    return search_provider.search(query, max_results=max_results, market=market, language=language)


def research_with_search(
    *,
    seed_topic: str,
    audience: str,
    market: str = "US",
    language: str = "en",
    business_goal: str = "grow qualified demand",
    max_results: int = 8,
    max_competitors: int = 5,
    max_opportunities: int = 12,
    fetch_live_pages: bool = True,
    provider: SearchProvider | None = None,
) -> tuple[list[SearchResult], ResearchReport]:
    search_results = discover_competitor_urls(
        seed_topic,
        audience,
        provider=provider,
        max_results=max_results,
        market=market,
        language=language,
    )
    report = ResearcherAgent(
        fetch_pages=fetch_live_pages,
        max_competitors=max_competitors,
        max_opportunities=max_opportunities,
    ).research(
        ResearchBrief(
            seed_topic=seed_topic,
            audience=audience,
            market=market,
            language=language,
            competitors=[result.url for result in search_results[:max_competitors]],
            business_goal=business_goal,
        )
    )
    return search_results, report


def search_results_to_dicts(results: list[SearchResult]) -> list[dict[str, object]]:
    return [asdict(result) for result in results]
