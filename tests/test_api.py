from fastapi.testclient import TestClient

from content_creator_agent.domain.models import SearchResult
from content_creator_agent.infrastructure.api.main import app
from content_creator_agent.config import settings


def test_root():
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert "Content Creator Agent" in response.json()["message"]


def test_create_content():
    settings.openai_api_key = ""
    with TestClient(app) as client:
        response = client.post(
            "/create-content",
            json={
                "topic": "AI tools for small business",
                "audience": "founders",
                "channel": "linkedin",
                "goal": "generate qualified leads",
                "tone": "practical",
                "keywords": ["automation"],
            },
        )

    assert response.status_code == 200
    data = response.json()
    assert data["used_llm"] is False
    assert data["draft"]["title"]
    assert "# " in data["final_markdown"]


def test_research_content_opportunities():
    with TestClient(app) as client:
        response = client.post(
            "/research-content-opportunities",
            json={
                "seed_topic": "AI lead qualification",
                "audience": "founders",
                "business_goal": "generate qualified leads",
                "fetch_live_pages": False,
                "competitor_pages": [
                    {
                        "url": "manual",
                        "title": "Competitor notes",
                        "text": "Competitors cover AI sales tools, lead scoring, CRM automation, and email templates.",
                    }
                ],
            },
        )

    assert response.status_code == 200
    data = response.json()
    assert data["keyword_opportunities"]
    assert data["low_competition_topics"]
    assert data["recommended_content_briefs"]


class FakeSearchProvider:
    def search(self, query: str, *, max_results: int = 10, market: str = "US", language: str = "en") -> list[SearchResult]:
        return [
            SearchResult(
                title="AI sales tools",
                url="https://example.com/ai-sales-tools",
                snippet="Lead scoring and CRM automation.",
                rank=1,
                source="fake",
            )
        ]


def test_browser_search():
    with TestClient(app) as client:
        app.state.search_provider = FakeSearchProvider()
        response = client.post(
            "/browser-search",
            json={"query": "AI lead qualification", "max_results": 3},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["results"][0]["url"] == "https://example.com/ai-sales-tools"


def test_browser_research_content_opportunities():
    with TestClient(app) as client:
        app.state.search_provider = FakeSearchProvider()
        response = client.post(
            "/browser-research-content-opportunities",
            json={
                "seed_topic": "AI lead qualification",
                "audience": "founders",
                "business_goal": "generate qualified leads",
                "fetch_live_pages": False,
            },
        )

    assert response.status_code == 200
    data = response.json()
    assert data["search_results"]
    assert data["research"]["keyword_opportunities"]
