from __future__ import annotations

from collections import Counter

from content_creator_agent.domain.models import KeywordOpportunity


COMMERCIAL_MODIFIERS = {"best", "tools", "software", "platform", "comparison", "alternatives", "pricing"}
INFORMATIONAL_MODIFIERS = {"how", "guide", "template", "examples", "checklist", "ideas", "strategy"}


def infer_intent(keyword: str) -> str:
    words = set(keyword.lower().split())
    if words & COMMERCIAL_MODIFIERS:
        return "commercial"
    if words & INFORMATIONAL_MODIFIERS:
        return "informational"
    if "for" in words:
        return "long-tail"
    return "educational"


def estimate_competition(keyword: str, coverage: int, total_competitors: int) -> str:
    word_count = len(keyword.split())
    coverage_ratio = coverage / max(total_competitors, 1)
    if coverage_ratio >= 0.75 and word_count <= 4:
        return "high"
    if coverage_ratio >= 0.4:
        return "medium"
    if word_count >= 5 or coverage <= 1:
        return "low"
    return "medium"


def score_keyword(keyword: str, topic_counter: Counter[str], total_competitors: int, audience: str) -> KeywordOpportunity:
    normalized = keyword.lower()
    coverage = topic_counter.get(normalized, 0)
    intent = infer_intent(normalized)
    competition = estimate_competition(normalized, coverage, total_competitors)
    specificity = min(len(normalized.split()) / 7, 1.0)
    audience_fit = 0.65 + (0.25 if audience.lower() in normalized else 0) + (0.10 if specificity >= 0.55 else 0)
    audience_fit = round(min(audience_fit, 1.0), 2)
    gap = 1 - (coverage / max(total_competitors, 1))
    if competition == "low":
        gap += 0.15
    content_gap_score = round(min(max(gap, 0), 1), 2)
    intent_bonus = {"commercial": 14, "long-tail": 12, "informational": 9, "educational": 6}[intent]
    competition_penalty = {"low": 0, "medium": 12, "high": 28, "unknown": 8}[competition]
    raw_score = 45 + int(audience_fit * 20) + int(content_gap_score * 25) + intent_bonus - competition_penalty
    opportunity_score = max(1, min(raw_score, 100))
    rationale = (
        f"{intent} intent, {competition} estimated competition, "
        f"{coverage} competitor mention(s), {content_gap_score:.2f} gap score."
    )
    return {
        "keyword": keyword,
        "intent": intent,
        "competition": competition,
        "audience_fit": audience_fit,
        "content_gap_score": content_gap_score,
        "competitor_coverage": coverage,
        "opportunity_score": opportunity_score,
        "rationale": rationale,
    }
