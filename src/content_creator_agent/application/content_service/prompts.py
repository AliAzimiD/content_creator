from __future__ import annotations

from content_creator_agent.domain.models import ContentBrief, ContentDraft, ContentPlan, ReviewNote


def build_strategy_prompt(brief: ContentBrief) -> str:
    keywords = ", ".join(brief.keywords) or "none provided"
    constraints = "; ".join(brief.constraints) or "none"
    return (
        "Create a concise content strategy as JSON with keys angle, audience_pain_points, "
        "key_messages, structure, call_to_action.\n"
        f"Topic: {brief.topic}\n"
        f"Audience: {brief.audience}\n"
        f"Channel: {brief.channel}\n"
        f"Goal: {brief.goal}\n"
        f"Tone: {brief.tone}\n"
        f"Language: {brief.language}\n"
        f"Keywords: {keywords}\n"
        f"Constraints: {constraints}"
    )


def build_draft_prompt(brief: ContentBrief, plan: ContentPlan) -> str:
    return (
        "Write a polished content draft as JSON with keys title, hook, sections, call_to_action. "
        "sections must be a list of objects with heading and body.\n"
        f"Brief: {brief}\n"
        f"Plan: {plan}"
    )


def fallback_plan(brief: ContentBrief) -> ContentPlan:
    primary_keyword = brief.keywords[0] if brief.keywords else brief.topic
    return {
        "angle": f"Show {brief.audience} how to use {brief.topic} to make progress on {brief.goal}.",
        "audience_pain_points": [
            f"Unclear where {primary_keyword} fits into daily work",
            "Too many options and not enough practical decision criteria",
            "Concern that effort will not translate into measurable results",
        ],
        "key_messages": [
            f"Start with a focused use case for {brief.topic}.",
            "Use simple workflows before adding advanced automation.",
            "Measure output quality, time saved, and business impact.",
        ],
        "structure": ["Hook", "Problem", "Practical framework", "Example workflow", "Call to action"],
        "call_to_action": f"Invite {brief.audience} to try one focused next step this week.",
    }


def fallback_draft(brief: ContentBrief, plan: ContentPlan) -> ContentDraft:
    title = f"{brief.topic}: a practical guide for {brief.audience}"
    if brief.channel == "linkedin":
        title = f"How {brief.audience} can use {brief.topic}"
    elif brief.channel == "email":
        title = f"A practical next step for {brief.topic}"

    return {
        "title": title,
        "hook": f"{brief.topic} gets useful when it is tied to a clear outcome: {brief.goal}.",
        "sections": [
            {
                "heading": "Why it matters",
                "body": (
                    f"For {brief.audience}, the opportunity is not to chase every trend. "
                    f"It is to use {brief.topic} where it removes friction, improves consistency, "
                    "or helps the team make better decisions."
                ),
            },
            {
                "heading": "A simple framework",
                "body": (
                    "Pick one workflow, define the expected output, set review criteria, and compare the "
                    "result against the current process. Keep the first version small enough to evaluate quickly."
                ),
            },
            {
                "heading": "What to measure",
                "body": (
                    "Track time saved, quality of the final asset, revision count, and whether the content "
                    "moves the audience toward the intended action."
                ),
            },
        ],
        "call_to_action": plan["call_to_action"],
    }


def review_draft(brief: ContentBrief, draft: ContentDraft) -> list[ReviewNote]:
    notes: list[ReviewNote] = []
    body = "\n".join(section["body"] for section in draft["sections"])
    if brief.goal.lower() not in (draft["hook"] + body + draft["call_to_action"]).lower():
        notes.append({"category": "goal", "note": "The draft could connect more directly to the stated goal.", "severity": "medium"})
    if brief.keywords and not any(keyword.lower() in (draft["title"] + body).lower() for keyword in brief.keywords):
        notes.append({"category": "seo", "note": "None of the requested keywords appear in the draft body.", "severity": "medium"})
    if len(body.split()) < 90 and brief.channel in {"blog", "newsletter", "landing_page"}:
        notes.append({"category": "depth", "note": "The draft is short for this channel and may need more detail.", "severity": "low"})
    if not notes:
        notes.append({"category": "editorial", "note": "Draft is aligned with the brief and ready for human review.", "severity": "low"})
    return notes


def render_markdown(draft: ContentDraft, review_notes: list[ReviewNote]) -> str:
    lines = [f"# {draft['title']}", "", draft["hook"], ""]
    for section in draft["sections"]:
        lines.extend([f"## {section['heading']}", "", section["body"], ""])
    lines.extend(["## Call to Action", "", draft["call_to_action"], "", "## Editorial Notes", ""])
    for note in review_notes:
        lines.append(f"- **{note['category']} ({note['severity']})**: {note['note']}")
    return "\n".join(lines).strip()
