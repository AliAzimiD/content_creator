from __future__ import annotations

from collections import Counter
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from content_creator_agent.application.research_service.scoring import score_keyword
from content_creator_agent.application.research_service.sources import fetch_competitor_page
from content_creator_agent.domain.models import (
    CompetitorPage,
    CompetitorSummary,
    ContentBrief,
    KeywordOpportunity,
    LowCompetitionTopic,
    ResearchBrief,
    ResearchReport,
)
from content_creator_agent.domain.text_processing import extract_keywords, normalize_terms


class ResearchState(TypedDict, total=False):
    brief: ResearchBrief
    pages: list[CompetitorPage]
    competitor_summary: list[CompetitorSummary]
    topic_counter: Counter[str]
    keyword_candidates: list[str]
    keyword_opportunities: list[KeywordOpportunity]
    low_competition_topics: list[LowCompetitionTopic]
    recommended_content_briefs: list[ContentBrief]
    limitations: list[str]


class ResearcherAgent:
    def __init__(self, *, fetch_pages: bool = True, max_competitors: int = 5, max_opportunities: int = 12) -> None:
        self._fetch_pages = fetch_pages
        self._max_competitors = max_competitors
        self._max_opportunities = max_opportunities
        self._graph = self._build_graph()

    def research(self, brief: ResearchBrief) -> ResearchReport:
        state = self._graph.invoke({"brief": brief})
        return ResearchReport(
            brief=brief,
            competitor_summary=state["competitor_summary"],
            keyword_opportunities=state["keyword_opportunities"],
            low_competition_topics=state["low_competition_topics"],
            recommended_content_briefs=state["recommended_content_briefs"],
            limitations=state["limitations"],
        )

    def _build_graph(self) -> Any:
        graph = StateGraph(ResearchState)
        graph.add_node("collect_competitors", self._collect_competitors)
        graph.add_node("extract_topics", self._extract_topics)
        graph.add_node("expand_keywords", self._expand_keywords)
        graph.add_node("score_opportunities", self._score_opportunities)
        graph.add_node("recommend_briefs", self._recommend_briefs)
        graph.add_edge(START, "collect_competitors")
        graph.add_edge("collect_competitors", "extract_topics")
        graph.add_edge("extract_topics", "expand_keywords")
        graph.add_edge("expand_keywords", "score_opportunities")
        graph.add_edge("score_opportunities", "recommend_briefs")
        graph.add_edge("recommend_briefs", END)
        return graph.compile()

    def _collect_competitors(self, state: ResearchState) -> ResearchState:
        brief = state["brief"]
        pages = list(brief.competitor_pages)
        limitations: list[str] = []
        urls_to_fetch = [url for url in brief.competitors if url][: self._max_competitors]
        if self._fetch_pages:
            pages.extend(fetch_competitor_page(url) for url in urls_to_fetch)
        elif urls_to_fetch:
            limitations.append("Competitor URL fetching was disabled; only pasted competitor text was analyzed.")

        if not pages:
            limitations.append("No competitor pages were provided; competition is estimated from long-tail specificity only.")
        failed = [page.url for page in pages if page.source.startswith("fetch_error")]
        if failed:
            limitations.append(f"Could not fetch {len(failed)} competitor URL(s); their coverage is excluded.")
        return {"pages": pages, "limitations": limitations}

    def _extract_topics(self, state: ResearchState) -> ResearchState:
        brief = state["brief"]
        counter: Counter[str] = Counter()
        summaries: list[CompetitorSummary] = []
        for page in state["pages"]:
            text = f"{page.title} {page.text}"
            topics = self._extract_topic_phrases(text, brief.seed_topic, brief.audience)
            for topic in topics:
                counter[topic] += 1
            summaries.append(
                {
                    "url": page.url,
                    "title": page.title or page.url,
                    "source": page.source,
                    "topics": topics[:8],
                    "content_depth": len(page.text.split()),
                }
            )
        return {"topic_counter": counter, "competitor_summary": summaries}

    def _expand_keywords(self, state: ResearchState) -> ResearchState:
        brief = state["brief"]
        seed = brief.seed_topic.lower().strip()
        audience = brief.audience.lower().strip()
        topic_terms = [topic for topic, _count in state["topic_counter"].most_common(20)]
        base_terms = normalize_terms([seed, *extract_keywords(seed), *topic_terms])
        modifiers = [
            f"best {seed} for {audience}",
            f"how to use {seed}",
            f"{seed} tools",
            f"{seed} strategy",
            f"{seed} template",
            f"{seed} checklist",
            f"{seed} examples",
            f"{seed} comparison",
            f"low cost {seed}",
            f"{seed} for {audience}",
            f"{audience} {seed} workflow",
        ]
        candidates = normalize_terms([*base_terms, *modifiers])
        return {"keyword_candidates": candidates}

    def _score_opportunities(self, state: ResearchState) -> ResearchState:
        brief = state["brief"]
        competitor_count = max(len([page for page in state["pages"] if page.text]), len(state["competitor_summary"]), 1)
        opportunities = [
            score_keyword(keyword, state["topic_counter"], competitor_count, brief.audience)
            for keyword in state["keyword_candidates"]
        ]
        opportunities.sort(key=lambda item: item["opportunity_score"], reverse=True)
        return {"keyword_opportunities": opportunities[: self._max_opportunities]}

    def _recommend_briefs(self, state: ResearchState) -> ResearchState:
        brief = state["brief"]
        low_competition = [
            opportunity
            for opportunity in state["keyword_opportunities"]
            if opportunity["competition"] in {"low", "medium"}
        ][:5]
        topics: list[LowCompetitionTopic] = []
        content_briefs: list[ContentBrief] = []
        for opportunity in low_competition:
            keyword = opportunity["keyword"]
            supporting = [
                candidate
                for candidate in state["keyword_candidates"]
                if candidate != keyword and any(part in candidate for part in keyword.split()[:2])
            ][:4]
            angle = self._angle_for_keyword(keyword, brief.audience, brief.business_goal)
            topics.append(
                {
                    "topic": keyword.title(),
                    "primary_keyword": keyword,
                    "opportunity_score": opportunity["opportunity_score"],
                    "angle": angle,
                    "recommended_channel": "blog",
                    "supporting_keywords": supporting,
                }
            )
            content_briefs.append(
                ContentBrief(
                    topic=keyword,
                    audience=brief.audience,
                    channel="blog",
                    goal=brief.business_goal,
                    tone="practical",
                    language=brief.language,
                    keywords=[keyword, *supporting],
                    constraints=[
                        "Use competitor gaps as positioning input.",
                        "Do not invent search volume or keyword difficulty.",
                    ],
                )
            )
        return {"low_competition_topics": topics, "recommended_content_briefs": content_briefs}

    @staticmethod
    def _extract_topic_phrases(text: str, seed_topic: str, audience: str) -> list[str]:
        words = normalize_terms(extract_keywords(text, limit=30))
        phrases = {seed_topic.lower(), audience.lower()}
        for index, word in enumerate(words):
            phrases.add(word)
            if index + 1 < len(words):
                phrases.add(f"{word} {words[index + 1]}")
            if index + 2 < len(words):
                phrases.add(f"{word} {words[index + 1]} {words[index + 2]}")
        return sorted(phrase for phrase in phrases if len(phrase) > 2)[:20]

    @staticmethod
    def _angle_for_keyword(keyword: str, audience: str, business_goal: str) -> str:
        return (
            f"Help {audience} evaluate {keyword} with practical criteria, simple examples, "
            f"and a clear path toward {business_goal}."
        )
