.PHONY: all install results figures lint typecheck test test-unit

all: install results figures

install:
	uv sync --locked

results:
	uv run scripts/run_all.py
	uv run scripts/explain_failures.py
	uv run scripts/update_readme.py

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
