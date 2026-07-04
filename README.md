# Content Creator Agent

An agentic app for turning a content brief into a strategy, draft, editorial review, and ready-to-use content package.

The project mirrors the `lex_tax_agent` structure with a cleaner content creation domain:

- `domain`: typed models and text utilities
- `application/content_service`: LangGraph workflow and prompt builders
- `infrastructure/api`: FastAPI routes and request/response models
- `cli.py`: Typer command-line entrypoint
- `tests`: focused workflow and API coverage

## Quick Start

```bash
uv sync
uv run content_creator_agent create-content --topic "AI tools for small business" --audience "founders" --channel linkedin
uv run fastapi dev src/content_creator_agent/infrastructure/api/main.py
```

Open the UI at <http://127.0.0.1:8000/content-ui>.

The app works without `OPENAI_API_KEY` by using deterministic planning and drafting templates. Add a key for LLM-generated drafts:

```bash
set OPENAI_API_KEY=your_key_here
set OPENAI_MODEL=gpt-4.1-mini
```

## API Example

```bash
curl -X POST http://127.0.0.1:8000/create-content ^
  -H "Content-Type: application/json" ^
  -d "{\"topic\":\"AI tools for small business\",\"audience\":\"founders\",\"channel\":\"linkedin\",\"goal\":\"generate qualified leads\",\"tone\":\"practical\"}"
```

## Researcher Agent

The researcher agent benchmarks competitor content, expands keyword ideas, estimates competition using transparent proxy signals, and recommends low-competition content briefs.

```bash
curl -X POST http://127.0.0.1:8000/research-content-opportunities ^
  -H "Content-Type: application/json" ^
  -d "{\"seed_topic\":\"AI lead qualification\",\"audience\":\"founders\",\"business_goal\":\"generate qualified leads\",\"fetch_live_pages\":false,\"competitor_pages\":[{\"url\":\"manual\",\"title\":\"Competitor notes\",\"text\":\"Competitors cover AI sales tools, lead scoring, CRM automation, and email templates.\"}]}"
```

The first version does not invent search volume or keyword difficulty. When paid SEO data is unavailable, it uses:

- competitor topic coverage
- long-tail specificity
- audience fit
- business intent
- content gap score

## MCP Research Server

The project also exposes the researcher as an MCP server:

```bash
content_creator_research_mcp
```

If running directly from the source tree:

```bash
set PYTHONPATH=src
python -m content_creator_agent.infrastructure.mcp.server
```

Tools:

- `browse_competitor_page`: fetch a competitor URL and extract readable title/text.
- `browser_search_competitors`: search the web with the local DuckDuckGo HTML provider and return result URLs.
- `browser_search_content_opportunities`: discover competitor URLs, fetch pages, and run opportunity research.
- `research_content_opportunities`: benchmark competitors, expand keywords, score low-competition topics, and return recommended content briefs.

Example MCP tool arguments for `research_content_opportunities`:

```json
{
  "seed_topic": "AI lead qualification",
  "audience": "founders",
  "business_goal": "generate qualified leads",
  "fetch_live_pages": false,
  "competitor_pages": [
    {
      "url": "manual",
      "title": "Competitor notes",
      "text": "Competitors cover AI sales tools, lead scoring, CRM automation, and email templates."
    }
  ]
}
```

## Local Search Provider

The browser-style research flow now supports automatic competitor discovery:

```bash
curl -X POST http://127.0.0.1:8000/browser-research-content-opportunities ^
  -H "Content-Type: application/json" ^
  -d "{\"seed_topic\":\"AI lead qualification\",\"audience\":\"founders\",\"business_goal\":\"generate qualified leads\",\"fetch_live_pages\":true}"
```

Current provider order:

1. Local HTML search providers for competitor discovery: DuckDuckGo first, Yahoo fallback when DuckDuckGo returns an anomaly challenge or no parseable results.
2. Built-in page fetcher for extracting readable competitor text.
3. Existing `ResearcherAgent` for keyword expansion, opportunity scoring, and content brief generation.

The local provider does not bypass CAPTCHA, login walls, or anti-bot systems. If one search engine blocks or changes markup, the app tries the next configured provider. If all providers fail, the endpoint returns an empty result set and a limitation note.

## Crawl4AI Extraction

Competitor page extraction supports Crawl4AI as an optional first-choice extractor. When installed, the app uses Crawl4AI to load pages with Playwright and return LLM-friendly Markdown. If Crawl4AI is missing or fails for a page, the app falls back to the built-in lightweight HTML extractor.

Install the optional crawler dependency:

```bash
pip install -e ".[crawl]"
crawl4ai-setup
```

Or install directly:

```bash
pip install crawl4ai
crawl4ai-setup
```

Disable Crawl4AI fallback behavior with:

```bash
set CONTENT_AGENT_USE_CRAWL4AI=false
```

## Development

```bash
uv run pytest
uv run ruff check .
```
