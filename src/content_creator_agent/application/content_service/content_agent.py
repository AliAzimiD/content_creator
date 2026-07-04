from __future__ import annotations

import json
from typing import Any, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph

from content_creator_agent.application.content_service.prompts import (
    build_draft_prompt,
    build_strategy_prompt,
    fallback_draft,
    fallback_plan,
    render_markdown,
    review_draft,
)
from content_creator_agent.domain.models import ContentBrief, ContentDraft, ContentPackage, ContentPlan, ReviewNote
from content_creator_agent.domain.text_processing import extract_keywords, normalize_terms


class ContentAgentState(TypedDict, total=False):
    brief: ContentBrief
    plan: ContentPlan
    draft: ContentDraft
    review_notes: list[ReviewNote]
    final_markdown: str
    used_llm: bool


class ContentCreatorAgent:
    def __init__(
        self,
        *,
        openai_api_key: str = "",
        model: str = "gpt-4.1-mini",
    ) -> None:
        self._llm = ChatOpenAI(model=model, api_key=openai_api_key, temperature=0.4) if openai_api_key else None
        self._graph = self._build_graph()

    def create(self, brief: ContentBrief) -> ContentPackage:
        state = self._graph.invoke({"brief": brief})
        return ContentPackage(
            brief=state["brief"],
            plan=state["plan"],
            draft=state["draft"],
            review_notes=state["review_notes"],
            final_markdown=state["final_markdown"],
            used_llm=state["used_llm"],
        )

    def _build_graph(self) -> Any:
        graph = StateGraph(ContentAgentState)
        graph.add_node("analyze_brief", self._analyze_brief)
        graph.add_node("plan_strategy", self._plan_strategy)
        graph.add_node("draft_content", self._draft_content)
        graph.add_node("review_content", self._review_content)
        graph.add_node("package_content", self._package_content)
        graph.add_edge(START, "analyze_brief")
        graph.add_edge("analyze_brief", "plan_strategy")
        graph.add_edge("plan_strategy", "draft_content")
        graph.add_edge("draft_content", "review_content")
        graph.add_edge("review_content", "package_content")
        graph.add_edge("package_content", END)
        return graph.compile()

    def _analyze_brief(self, state: ContentAgentState) -> ContentAgentState:
        brief = state["brief"]
        keywords = normalize_terms([*brief.keywords, *extract_keywords(f"{brief.topic} {brief.goal}")])
        return {"brief": ContentBrief(**{**brief.__dict__, "keywords": keywords})}

    def _plan_strategy(self, state: ContentAgentState) -> ContentAgentState:
        brief = state["brief"]
        if self._llm is None:
            return {"plan": fallback_plan(brief), "used_llm": False}

        response = self._llm.invoke(
            [
                SystemMessage(content="You are a senior content strategist. Return valid compact JSON only."),
                HumanMessage(content=build_strategy_prompt(brief)),
            ]
        )
        return {"plan": self._coerce_plan(str(response.content), brief), "used_llm": True}

    def _draft_content(self, state: ContentAgentState) -> ContentAgentState:
        brief = state["brief"]
        plan = state["plan"]
        if self._llm is None:
            return {"draft": fallback_draft(brief, plan)}

        response = self._llm.invoke(
            [
                SystemMessage(content="You are an expert content writer. Return valid compact JSON only."),
                HumanMessage(content=build_draft_prompt(brief, plan)),
            ]
        )
        return {"draft": self._coerce_draft(str(response.content), brief, plan)}

    def _review_content(self, state: ContentAgentState) -> ContentAgentState:
        return {"review_notes": review_draft(state["brief"], state["draft"])}

    def _package_content(self, state: ContentAgentState) -> ContentAgentState:
        return {"final_markdown": render_markdown(state["draft"], state["review_notes"])}

    def _coerce_plan(self, raw: str, brief: ContentBrief) -> ContentPlan:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return fallback_plan(brief)
        fallback = fallback_plan(brief)
        return {
            "angle": str(data.get("angle") or fallback["angle"]),
            "audience_pain_points": self._list_of_strings(data.get("audience_pain_points"), fallback["audience_pain_points"]),
            "key_messages": self._list_of_strings(data.get("key_messages"), fallback["key_messages"]),
            "structure": self._list_of_strings(data.get("structure"), fallback["structure"]),
            "call_to_action": str(data.get("call_to_action") or fallback["call_to_action"]),
        }

    def _coerce_draft(self, raw: str, brief: ContentBrief, plan: ContentPlan) -> ContentDraft:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return fallback_draft(brief, plan)
        fallback = fallback_draft(brief, plan)
        sections = data.get("sections")
        if not isinstance(sections, list):
            sections = fallback["sections"]
        clean_sections = [
            {"heading": str(section.get("heading", "Section")), "body": str(section.get("body", ""))}
            for section in sections
            if isinstance(section, dict)
        ]
        return {
            "title": str(data.get("title") or fallback["title"]),
            "hook": str(data.get("hook") or fallback["hook"]),
            "sections": clean_sections or fallback["sections"],
            "call_to_action": str(data.get("call_to_action") or fallback["call_to_action"]),
        }

    @staticmethod
    def _list_of_strings(value: object, fallback: list[str]) -> list[str]:
        if not isinstance(value, list):
            return fallback
        result = [str(item) for item in value if str(item).strip()]
        return result or fallback
