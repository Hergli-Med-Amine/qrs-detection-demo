.PHONY: all install figures lint typecheck test test-unit

all: install figures

install:
	uv sync --locked

figures:
	uv run scripts/make_figures.py

lint:
	uv run ruff check .
	uv run ruff format --check .

typecheck:
	uv run mypy

test:
	uv run pytest

test-unit:
	uv run pytest -m "not integration"
