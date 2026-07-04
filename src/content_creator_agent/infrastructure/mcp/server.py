from __future__ import annotations

from dataclasses import asdict
from typing import Any

from content_creator_agent.application.research_service.researcher_agent import ResearcherAgent
from content_creator_agent.application.research_service.sources import fetch_competitor_page
from content_creator_agent.application.search_service.providers import FallbackSearchProvider
from content_creator_agent.application.search_service.search_research import research_with_search, search_results_to_dicts
from content_creator_agent.domain.models import CompetitorPage, ResearchBrief, ResearchReport


def competitor_page_from_payload(payload: dict[str, Any]) -> CompetitorPage:
    return CompetitorPage(
        url=str(payload.get("url") or "manual"),
        title=str(payload.get("title") or ""),
        text=str(payload.get("text") or ""),
        source=str(payload.get("source") or "manual"),
    )


def research_report_to_dict(report: ResearchReport) -> dict[str, Any]:
    return {
        "brief": asdict(report.brief),
        "competitor_summary": report.competitor_summary,
        "keyword_opportunities": report.keyword_opportunities,
        "low_competition_topics": report.low_competition_topics,
        "recommended_content_briefs": [asdict(brief) for brief in report.recommended_content_briefs],
        "limitations": report.limitations,
    }


def run_research_tool(
    seed_topic: str,
    audience: str,
    market: str = "US",
    language: str = "en",
    competitors: list[str] | None = None,
    competitor_pages: list[dict[str, Any]] | None = None,
    business_goal: str = "grow qualified demand",
    fetch_live_pages: bool = True,
    max_competitors: int = 5,
    max_opportunities: int = 12,
) -> dict[str, Any]:
    """Run competitor and keyword research for a content topic."""
    brief = ResearchBrief(
        seed_topic=seed_topic,
        audience=audience,
        market=market,
        language=language,
        competitors=competitors or [],
        competitor_pages=[competitor_page_from_payload(page) for page in competitor_pages or []],
        business_goal=business_goal,
    )
    report = ResearcherAgent(
        fetch_pages=fetch_live_pages,
        max_competitors=max_competitors,
        max_opportunities=max_opportunities,
    ).research(brief)
    return research_report_to_dict(report)


def browse_competitor_page_tool(url: str, timeout_seconds: int = 8) -> dict[str, Any]:
    """Fetch and extract readable text from a competitor page."""
    page = fetch_competitor_page(url, timeout_seconds=timeout_seconds)
    return asdict(page)


def browser_search_tool(
    query: str,
    market: str = "US",
    language: str = "en",
    max_results: int = 10,
) -> dict[str, Any]:
    """Search the web with the local DuckDuckGo HTML provider."""
    results = FallbackSearchProvider().search(
        query,
        max_results=max_results,
        market=market,
        language=language,
    )
    return {
        "query": query,
        "results": search_results_to_dicts(results),
        "limitations": [] if results else ["No search results were returned by the local search providers."],
    }


def browser_research_tool(
    seed_topic: str,
    audience: str,
    market: str = "US",
    language: str = "en",
    business_goal: str = "grow qualified demand",
    max_results: int = 8,
    max_competitors: int = 5,
    max_opportunities: int = 12,
    fetch_live_pages: bool = True,
) -> dict[str, Any]:
    """Discover competitor URLs with local web search, then run content opportunity research."""
    search_results, report = research_with_search(
        seed_topic=seed_topic,
        audience=audience,
        market=market,
        language=language,
        business_goal=business_goal,
        max_results=max_results,
        max_competitors=max_competitors,
        max_opportunities=max_opportunities,
        fetch_live_pages=fetch_live_pages,
    )
    return {
        "search_results": search_results_to_dicts(search_results),
        "research": research_report_to_dict(report),
    }


def create_mcp_server() -> Any:
    from mcp.server.fastmcp import FastMCP

    server = FastMCP("content-creator-research")

    @server.tool()
    def browse_competitor_page(url: str, timeout_seconds: int = 8) -> dict[str, Any]:
        """Fetch a competitor URL and return extracted title/text for research."""
        return browse_competitor_page_tool(url=url, timeout_seconds=timeout_seconds)

    @server.tool()
    def browser_search_competitors(
        query: str,
        market: str = "US",
        language: str = "en",
        max_results: int = 10,
    ) -> dict[str, Any]:
        """
        Search the web through local HTML search providers and return competitor/result URLs.

        This tool does not bypass CAPTCHA, login walls, or anti-bot systems. It is intended for light local research.
        """
        return browser_search_tool(query=query, market=market, language=language, max_results=max_results)

    @server.tool()
    def browser_search_content_opportunities(
        seed_topic: str,
        audience: str,
        market: str = "US",
        language: str = "en",
        business_goal: str = "grow qualified demand",
        max_results: int = 8,
        max_competitors: int = 5,
        max_opportunities: int = 12,
        fetch_live_pages: bool = True,
    ) -> dict[str, Any]:
        """
        Search the web for competitor URLs, fetch the top pages, and run the keyword/content opportunity workflow.
        """
        return browser_research_tool(
            seed_topic=seed_topic,
            audience=audience,
            market=market,
            language=language,
            business_goal=business_goal,
            max_results=max_results,
            max_competitors=max_competitors,
            max_opportunities=max_opportunities,
            fetch_live_pages=fetch_live_pages,
        )

    @server.tool()
    def research_content_opportunities(
        seed_topic: str,
        audience: str,
        market: str = "US",
        language: str = "en",
        competitors: list[str] | None = None,
        competitor_pages: list[dict[str, Any]] | None = None,
        business_goal: str = "grow qualified demand",
        fetch_live_pages: bool = True,
        max_competitors: int = 5,
        max_opportunities: int = 12,
    ) -> dict[str, Any]:
        """
        Benchmark competitor content, expand keyword ideas, score low-competition topics,
        and return recommended content briefs.

        When SEO APIs are unavailable, competition and opportunity scores are transparent
        proxy estimates based on competitor coverage, long-tail specificity, intent, and audience fit.
        """
        return run_research_tool(
            seed_topic=seed_topic,
            audience=audience,
            market=market,
            language=language,
            competitors=competitors,
            competitor_pages=competitor_pages,
            business_goal=business_goal,
            fetch_live_pages=fetch_live_pages,
            max_competitors=max_competitors,
            max_opportunities=max_opportunities,
        )

    return server


def main() -> None:
    create_mcp_server().run()


if __name__ == "__main__":
    main()
