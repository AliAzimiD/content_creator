FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

COPY pyproject.toml README.md ./
RUN uv sync --no-cache

COPY src/content_creator_agent content_creator_agent/

CMD ["/app/.venv/bin/fastapi", "run", "content_creator_agent/infrastructure/api/main.py", "--port", "8000", "--host", "0.0.0.0"]
