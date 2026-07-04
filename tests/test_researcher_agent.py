from content_creator_agent.application.research_service.researcher_agent import ResearcherAgent
from content_creator_agent.domain.models import CompetitorPage, ResearchBrief


def test_researcher_agent_finds_low_competition_topics_from_manual_pages():
    brief = ResearchBrief(
        seed_topic="AI lead qualification",
        audience="founders",
        competitor_pages=[
            CompetitorPage(
                url="manual-1",
                title="AI sales tools",
                text="AI sales tools cover productivity, automation, CRM workflows, and lead scoring.",
            ),
            CompetitorPage(
                url="manual-2",
                title="Marketing automation guide",
                text="Marketing automation content covers email workflows, templates, and reporting.",
            ),
        ],
    )

    report = ResearcherAgent(fetch_pages=False).research(brief)

    assert report.competitor_summary
    assert report.keyword_opportunities
    assert report.low_competition_topics
    assert report.recommended_content_briefs
    assert all(opportunity["opportunity_score"] > 0 for opportunity in report.keyword_opportunities)
