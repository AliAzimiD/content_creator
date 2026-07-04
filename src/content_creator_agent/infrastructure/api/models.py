from content_creator_agent.domain.models import Channel
from pydantic import BaseModel, Field


class ContentRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    audience: str = Field(..., min_length=1)
    channel: Channel = "blog"
    goal: str = "educate"
    tone: str = "clear"
    language: str = "en"
    keywords: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)


class ContentPlanResponse(BaseModel):
    angle: str
    audience_pain_points: list[str]
    key_messages: list[str]
    structure: list[str]
    call_to_action: str


class DraftSectionResponse(BaseModel):
    heading: str
    body: str


class ContentDraftResponse(BaseModel):
    title: str
    hook: str
    sections: list[DraftSectionResponse]
    call_to_action: str


class ReviewNoteResponse(BaseModel):
    category: str
    note: str
    severity: str


class ContentResponse(BaseModel):
    plan: ContentPlanResponse
    draft: ContentDraftResponse
    review_notes: list[ReviewNoteResponse]
    final_markdown: str
    used_llm: bool


class CompetitorPageRequest(BaseModel):
    url: str = ""
    title: str = ""
    text: str = ""


class ResearchRequest(BaseModel):
    seed_topic: str = Field(..., min_length=1)
    audience: str = Field(..., min_length=1)
    market: str = "US"
    language: str = "en"
    competitors: list[str] = Field(default_factory=list)
    competitor_pages: list[CompetitorPageRequest] = Field(default_factory=list)
    business_goal: str = "grow qualified demand"
    fetch_live_pages: bool = True


class CompetitorSummaryResponse(BaseModel):
    url: str
    title: str
    source: str
    topics: list[str]
    content_depth: int


class KeywordOpportunityResponse(BaseModel):
    keyword: str
    intent: str
    competition: str
    audience_fit: float
    content_gap_score: float
    competitor_coverage: int
    opportunity_score: int
    rationale: str


class LowCompetitionTopicResponse(BaseModel):
    topic: str
    primary_keyword: str
    opportunity_score: int
    angle: str
    recommended_channel: Channel
    supporting_keywords: list[str]


class RecommendedBriefResponse(BaseModel):
    topic: str
    audience: str
    channel: Channel
    goal: str
    tone: str
    language: str
    keywords: list[str]
    constraints: list[str]


class ResearchResponse(BaseModel):
    competitor_summary: list[CompetitorSummaryResponse]
    keyword_opportunities: list[KeywordOpportunityResponse]
    low_competition_topics: list[LowCompetitionTopicResponse]
    recommended_content_briefs: list[RecommendedBriefResponse]
    limitations: list[str]


class BrowserSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    market: str = "US"
    language: str = "en"
    max_results: int = Field(default=10, ge=1, le=20)


class SearchResultResponse(BaseModel):
    title: str
    url: str
    snippet: str = ""
    rank: int
    source: str


class BrowserSearchResponse(BaseModel):
    query: str
    results: list[SearchResultResponse]
    limitations: list[str]


class BrowserResearchRequest(BaseModel):
    seed_topic: str = Field(..., min_length=1)
    audience: str = Field(..., min_length=1)
    market: str = "US"
    language: str = "en"
    business_goal: str = "grow qualified demand"
    max_results: int = Field(default=8, ge=1, le=20)
    max_competitors: int = Field(default=5, ge=1, le=10)
    max_opportunities: int = Field(default=12, ge=1, le=25)
    fetch_live_pages: bool = True


class BrowserResearchResponse(BaseModel):
    search_results: list[SearchResultResponse]
    research: ResearchResponse


class EvalRequest(BaseModel):
    pass


class ResetMemoryRequest(BaseModel):
    pass
