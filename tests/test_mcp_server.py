from content_creator_agent.infrastructure.mcp.server import browser_search_tool, run_research_tool


def test_run_research_tool_returns_serializable_report():
    report = run_research_tool(
        seed_topic="AI lead qualification",
        audience="founders",
        competitor_pages=[
            {
                "url": "manual",
                "title": "Competitor notes",
                "text": "Competitors cover AI sales tools, lead scoring, CRM automation, and templates.",
            }
        ],
        fetch_live_pages=False,
    )

    assert report["keyword_opportunities"]
    assert report["low_competition_topics"]
    assert report["recommended_content_briefs"]
    assert report["brief"]["seed_topic"] == "AI lead qualification"


def test_browser_search_tool_shape_when_provider_returns_no_results():
    result = browser_search_tool("unlikely query", max_results=1)

    assert result["query"] == "unlikely query"
    assert "results" in result
    assert "limitations" in result
