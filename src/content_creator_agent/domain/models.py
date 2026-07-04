from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, TypedDict


Channel = Literal["blog", "linkedin", "x", "email", "newsletter", "video_script", "landing_page"]


@dataclass(frozen=True)
class ContentBrief:
    topic: str
    audience: str
    channel: Channel = "blog"
    goal: str = "educate"
    tone: str = "clear"
    language: str = "en"
    keywords: list[str] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)


class ContentPlan(TypedDict):
    angle: str
    audience_pain_points: list[str]
    key_messages: list[str]
    structure: list[str]
    call_to_action: str


class DraftSection(TypedDict):
    heading: str
    body: str


class ContentDraft(TypedDict):
    title: str
    hook: str
    sections: list[DraftSection]
    call_to_action: str


class ReviewNote(TypedDict):
    category: str
    note: str
    severity: Literal["low", "medium", "high"]


@dataclass(frozen=True)
class ContentPackage:
    brief: ContentBrief
    plan: ContentPlan
    draft: ContentDraft
    review_notes: list[ReviewNote]
    final_markdown: str
    used_llm: bool


@dataclass(frozen=True)
class CompetitorPage:
    url: str
    title: str = ""
    text: str = ""
    source: str = "manual"


@dataclass(frozen=True)
class ResearchBrief:
    seed_topic: str
    audience: str
    market: str = "US"
    language: str = "en"
    competitors: list[str] = field(default_factory=list)
    competitor_pages: list[CompetitorPage] = field(default_factory=list)
    business_goal: str = "grow qualified demand"


class CompetitorSummary(TypedDict):
    url: str
    title: str
    source: str
    topics: list[str]
    content_depth: int


class KeywordOpportunity(TypedDict):
    keyword: str
    intent: str
    competition: Literal["low", "medium", "high", "unknown"]
    audience_fit: float
    content_gap_score: float
    competitor_coverage: int
    opportunity_score: int
    rationale: str


class LowCompetitionTopic(TypedDict):
    topic: str
    primary_keyword: str
    opportunity_score: int
    angle: str
    recommended_channel: Channel
    supporting_keywords: list[str]


@dataclass(frozen=True)
class ResearchReport:
    brief: ResearchBrief
    competitor_summary: list[CompetitorSummary]
    keyword_opportunities: list[KeywordOpportunity]
    low_competition_topics: list[LowCompetitionTopic]
    recommended_content_briefs: list[ContentBrief]
    limitations: list[str]


@dataclass(frozen=True)
class SearchResult:
    title: str
    url: str
    snippet: str = ""
    rank: int = 0
    source: str = "search"
