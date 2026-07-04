from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from content_creator_agent.application.content_service.content_agent import ContentCreatorAgent
from content_creator_agent.application.research_service.researcher_agent import ResearcherAgent
from content_creator_agent.application.search_service.providers import FallbackSearchProvider
from content_creator_agent.application.search_service.search_research import research_with_search
from content_creator_agent.config import settings
from content_creator_agent.domain.models import CompetitorPage, ContentBrief, ResearchBrief

from .models import (
    BrowserResearchRequest,
    BrowserResearchResponse,
    BrowserSearchRequest,
    BrowserSearchResponse,
    ContentRequest,
    ContentResponse,
    EvalRequest,
    ResearchRequest,
    ResearchResponse,
    ResetMemoryRequest,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.content_agent = ContentCreatorAgent(
        openai_api_key=settings.openai_api_key,
        model=settings.openai_model,
    )
    app.state.researcher_agent = ResearcherAgent()
    app.state.search_provider = FallbackSearchProvider()
    yield


app = FastAPI(
    title="Content Creator Agent API",
    description="Agentic API for planning, drafting, reviewing, and packaging content.",
    docs_url="/docs",
    lifespan=lifespan,
)


@app.get("/")
async def root():
    return {"message": "Welcome to Content Creator Agent API. Visit /docs for documentation."}


@app.get("/content-ui", response_class=HTMLResponse)
async def content_ui():
    return HTMLResponse(
        """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Content Creator Agent</title>
  <style>
    body { font-family: system-ui, Segoe UI, sans-serif; margin: 0; background: #f7f8fb; color: #111827; }
    main { max-width: 1180px; margin: 0 auto; padding: 28px; }
    .grid { display: grid; grid-template-columns: minmax(280px, 360px) 1fr; gap: 20px; align-items: start; }
    .stack { display: grid; gap: 20px; }
    label { display: block; font-size: 13px; font-weight: 650; margin: 14px 0 6px; }
    input, textarea, select { width: 100%; box-sizing: border-box; padding: 10px 12px; border: 1px solid #cbd5e1; border-radius: 6px; font: inherit; background: white; }
    textarea { min-height: 86px; resize: vertical; }
    button { margin-top: 16px; padding: 10px 14px; border: 0; border-radius: 6px; background: #155e75; color: white; font-weight: 700; cursor: pointer; }
    button.secondary { background: #334155; }
    pre, .panel { background: white; border: 1px solid #dbe3ef; border-radius: 8px; padding: 16px; white-space: pre-wrap; overflow: auto; }
    .muted { color: #64748b; }
    @media (max-width: 820px) { .grid { grid-template-columns: 1fr; } main { padding: 18px; } }
  </style>
</head>
<body>
<main>
  <h1>Content Creator Agent</h1>
  <p class="muted">Plan, draft, review, and package a content brief.</p>
  <div class="grid">
    <section class="stack">
    <div class="panel">
      <label>Topic</label>
      <input id="topic" value="AI tools for small business" />
      <label>Audience</label>
      <input id="audience" value="founders" />
      <label>Channel</label>
      <select id="channel">
        <option>blog</option><option selected>linkedin</option><option>x</option><option>email</option>
        <option>newsletter</option><option>video_script</option><option>landing_page</option>
      </select>
      <label>Goal</label>
      <input id="goal" value="generate qualified leads" />
      <label>Tone</label>
      <input id="tone" value="practical" />
      <label>Keywords, comma-separated</label>
      <input id="keywords" value="AI workflow, automation" />
      <label>Constraints</label>
      <textarea id="constraints">Avoid hype. Include measurable outcomes.</textarea>
      <button onclick="createContent()">Create Content</button>
    </div>
    <div class="panel">
      <h2>Research</h2>
      <label>Competitor URLs, one per line</label>
      <textarea id="competitors">https://zapier.com/blog/best-ai-productivity-tools/
https://www.hubspot.com/artificial-intelligence</textarea>
      <label>Pasted competitor notes or page text</label>
      <textarea id="competitorText">Competitor pages focus on broad AI tools, productivity, templates, automation, and general business use cases.</textarea>
      <button class="secondary" onclick="researchContent()">Research Opportunities</button>
      <button class="secondary" onclick="browserResearchContent()">Search Web + Research</button>
    </div>
    </section>
    <section>
      <h2>Final Package</h2>
      <pre id="output">Waiting for a brief...</pre>
      <h2>Research Output</h2>
      <pre id="researchOutput">Waiting for research...</pre>
    </section>
  </div>
</main>
<script>
async function createContent() {
  const payload = {
    topic: document.getElementById("topic").value,
    audience: document.getElementById("audience").value,
    channel: document.getElementById("channel").value,
    goal: document.getElementById("goal").value,
    tone: document.getElementById("tone").value,
    keywords: document.getElementById("keywords").value.split(",").map(v => v.trim()).filter(Boolean),
    constraints: document.getElementById("constraints").value.split("\\n").map(v => v.trim()).filter(Boolean)
  };
  document.getElementById("output").textContent = "Creating...";
  const response = await fetch("/create-content", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload)
  });
  const data = await response.json();
  document.getElementById("output").textContent = data.final_markdown || JSON.stringify(data, null, 2);
}
async function researchContent() {
  const competitorText = document.getElementById("competitorText").value.trim();
  const payload = {
    seed_topic: document.getElementById("topic").value,
    audience: document.getElementById("audience").value,
    business_goal: document.getElementById("goal").value,
    language: "en",
    competitors: document.getElementById("competitors").value.split("\\n").map(v => v.trim()).filter(Boolean),
    competitor_pages: competitorText ? [{url: "manual-notes", title: "Manual competitor notes", text: competitorText}] : [],
    fetch_live_pages: true
  };
  document.getElementById("researchOutput").textContent = "Researching...";
  const response = await fetch("/research-content-opportunities", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload)
  });
  const data = await response.json();
  document.getElementById("researchOutput").textContent = JSON.stringify(data, null, 2);
}
async function browserResearchContent() {
  const payload = {
    seed_topic: document.getElementById("topic").value,
    audience: document.getElementById("audience").value,
    business_goal: document.getElementById("goal").value,
    language: "en",
    max_results: 8,
    max_competitors: 5,
    fetch_live_pages: true
  };
  document.getElementById("researchOutput").textContent = "Searching web and researching...";
  const response = await fetch("/browser-research-content-opportunities", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload)
  });
  const data = await response.json();
  document.getElementById("researchOutput").textContent = JSON.stringify(data, null, 2);
}
</script>
</body>
</html>
        """
    )


def _research_response_from_report(report) -> ResearchResponse:
    return ResearchResponse(
        competitor_summary=report.competitor_summary,
        keyword_opportunities=report.keyword_opportunities,
        low_competition_topics=report.low_competition_topics,
        recommended_content_briefs=[brief.__dict__ for brief in report.recommended_content_briefs],
        limitations=report.limitations,
    )


@app.post("/create-content", response_model=ContentResponse)
async def create_content(request: ContentRequest):
    agent: ContentCreatorAgent = app.state.content_agent
    package = agent.create(
        ContentBrief(
            topic=request.topic,
            audience=request.audience,
            channel=request.channel,
            goal=request.goal,
            tone=request.tone,
            language=request.language,
            keywords=request.keywords,
            constraints=request.constraints,
        )
    )
    return ContentResponse(
        plan=package.plan,
        draft=package.draft,
        review_notes=package.review_notes,
        final_markdown=package.final_markdown,
        used_llm=package.used_llm,
    )


@app.post("/research-content-opportunities", response_model=ResearchResponse)
async def research_content_opportunities(request: ResearchRequest):
    agent = ResearcherAgent(fetch_pages=request.fetch_live_pages)
    report = agent.research(
        ResearchBrief(
            seed_topic=request.seed_topic,
            audience=request.audience,
            market=request.market,
            language=request.language,
            competitors=request.competitors,
            competitor_pages=[
                CompetitorPage(url=page.url or "manual", title=page.title, text=page.text, source="manual")
                for page in request.competitor_pages
            ],
            business_goal=request.business_goal,
        )
    )
    return _research_response_from_report(report)


@app.post("/browser-search", response_model=BrowserSearchResponse)
async def browser_search(request: BrowserSearchRequest):
    provider = app.state.search_provider
    results = provider.search(
        request.query,
        max_results=request.max_results,
        market=request.market,
        language=request.language,
    )
    limitations = [] if results else ["No search results were returned by the local search providers."]
    return BrowserSearchResponse(query=request.query, results=[result.__dict__ for result in results], limitations=limitations)


@app.post("/browser-research-content-opportunities", response_model=BrowserResearchResponse)
async def browser_research_content_opportunities(request: BrowserResearchRequest):
    search_results, report = research_with_search(
        seed_topic=request.seed_topic,
        audience=request.audience,
        market=request.market,
        language=request.language,
        business_goal=request.business_goal,
        max_results=request.max_results,
        max_competitors=request.max_competitors,
        max_opportunities=request.max_opportunities,
        fetch_live_pages=request.fetch_live_pages,
        provider=app.state.search_provider,
    )
    return BrowserResearchResponse(
        search_results=[result.__dict__ for result in search_results],
        research=_research_response_from_report(report),
    )


@app.post("/eval")
async def eval_content(request: EvalRequest):
    return {"message": "Eval request received", "request": request.model_dump()}


@app.post("/reset-memory")
async def reset_memory(request: ResetMemoryRequest):
    return {"message": "Reset memory request received", "request": request.model_dump()}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
