from __future__ import annotations

import json
from pathlib import Path

import typer

from content_creator_agent.application.content_service.content_agent import ContentCreatorAgent
from content_creator_agent.config import settings
from content_creator_agent.domain.models import Channel, ContentBrief

app = typer.Typer()


@app.callback()
def main() -> None:
    """Content Creator Agent command-line tools."""


@app.command()
def create_content(
    topic: str = typer.Option(..., help="Content topic or idea."),
    audience: str = typer.Option(..., help="Target audience."),
    channel: Channel = typer.Option("blog", help="Content channel."),
    goal: str = typer.Option("educate", help="Business or editorial goal."),
    tone: str = typer.Option("clear", help="Desired voice and tone."),
    language: str = typer.Option(settings.content_agent_default_language, help="Output language."),
    keyword: list[str] = typer.Option(None, help="Keyword to include. Can be repeated."),
    constraint: list[str] = typer.Option(None, help="Editorial constraint. Can be repeated."),
    output: Path | None = typer.Option(None, help="Optional path for the final Markdown package."),
) -> None:
    """Create a content package from a brief."""
    brief = ContentBrief(
        topic=topic,
        audience=audience,
        channel=channel,
        goal=goal,
        tone=tone,
        language=language,
        keywords=keyword or [],
        constraints=constraint or [],
    )
    package = ContentCreatorAgent(
        openai_api_key=settings.openai_api_key,
        model=settings.openai_model,
    ).create(brief)

    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(package.final_markdown, encoding="utf-8")
        typer.echo(f"Wrote content package to {output}")
        return

    typer.echo(
        json.dumps(
            {
                "plan": package.plan,
                "draft": package.draft,
                "review_notes": package.review_notes,
                "final_markdown": package.final_markdown,
                "used_llm": package.used_llm,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    app()
