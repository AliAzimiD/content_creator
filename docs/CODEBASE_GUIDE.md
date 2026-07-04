# Codebase Guide

This project follows the structure of `lex_tax_agent` while changing the domain from legal GraphRAG to content creation.

```mermaid
flowchart LR
    A["ContentRequest / CLI options"] --> B["ContentBrief"]
    B --> C["ContentCreatorAgent"]
    C --> D["Analyze brief"]
    D --> E["Plan strategy"]
    E --> F["Draft content"]
    F --> G["Review content"]
    G --> H["Render Markdown package"]
```

```mermaid
flowchart LR
    A["ResearchRequest"] --> B["ResearchBrief"]
    B --> C["ResearcherAgent"]
    C --> D["Collect competitor pages"]
    D --> E["Extract topic signals"]
    E --> F["Expand keyword candidates"]
    F --> G["Score opportunities"]
    G --> H["Recommend content briefs"]
```

```mermaid
flowchart LR
    A["Seed topic + audience"] --> B["FallbackSearchProvider"]
    B --> C["DuckDuckGo HTML"]
    B --> D["Yahoo HTML fallback"]
    C --> E["SearchResult URLs"]
    D --> E
    E --> F["ResearchBrief competitors"]
    F --> G["Crawl4AI extractor"]
    G --> H["Lightweight HTML fallback"]
    H --> I["ResearcherAgent"]
    I --> J["Opportunity report"]
```

## Main Components

- `content_creator_agent.domain.models`: stable domain contracts.
- `content_creator_agent.application.content_service.content_agent`: LangGraph workflow.
- `content_creator_agent.application.content_service.prompts`: prompt and deterministic fallback logic.
- `content_creator_agent.application.research_service.researcher_agent`: competitor and keyword research workflow.
- `content_creator_agent.application.research_service.sources`: Crawl4AI-first competitor extraction with lightweight HTML fallback.
- `content_creator_agent.application.research_service.scoring`: transparent proxy scoring for opportunities.
- `content_creator_agent.application.search_service.providers`: local search provider contracts, DuckDuckGo HTML implementation, Yahoo HTML fallback, and provider fallback orchestration.
- `content_creator_agent.application.search_service.search_research`: search-backed competitor discovery and research orchestration.
- `content_creator_agent.infrastructure.api.main`: FastAPI app and browser UI.
- `content_creator_agent.infrastructure.mcp.server`: MCP stdio server exposing research tools.
- `content_creator_agent.cli`: Typer command for local content generation.

## Behavior

The agent uses OpenAI when `OPENAI_API_KEY` is configured. Without a key, it still returns a complete deterministic package, which keeps tests and local development reliable.
