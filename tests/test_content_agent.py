from content_creator_agent.application.content_service.content_agent import ContentCreatorAgent
from content_creator_agent.domain.models import ContentBrief


def test_content_agent_creates_package_without_llm():
    brief = ContentBrief(
        topic="AI tools for small business",
        audience="founders",
        channel="linkedin",
        goal="generate qualified leads",
        tone="practical",
        keywords=["automation"],
    )

    package = ContentCreatorAgent().create(brief)

    assert package.used_llm is False
    assert package.plan["angle"]
    assert package.draft["title"]
    assert "Call to Action" in package.final_markdown
    assert package.review_notes
