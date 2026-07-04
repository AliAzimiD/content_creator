.PHONY: test lint api

test:
	uv run pytest

lint:
	uv run ruff check .

api:
	uv run fastapi dev src/content_creator_agent/infrastructure/api/main.py
