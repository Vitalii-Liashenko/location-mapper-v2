# location-mapper

A service that maps free-form location names to cities.

## Commands

```bash
uv sync
git config core.hooksPath .githooks    # once after cloning
docker compose up -d                   # PostgreSQL 5433, Chroma 8002
uv run alembic upgrade head            # database schema without starting the app
uv run location-mapper                 # migrations + http://localhost:8082/docs
uv run ruff format . && uv run ruff check .
uv run mypy
uv run pytest
```

## Request flow

`POST /api/locations/match` → `api/matching.py` → `MatchingService.match` (`services/matching.py`):

1. `find_candidates`: same-name cities (PostgreSQL, up to 20) + top `TOP_K` (Chroma), in the country.
2. The LLM picks among them (structured output, one retry); IDs outside them are dropped.
3. City data by ID from PostgreSQL (region, population optional), once each, sorted by confidence.
4. Only with `doYourBest` and no matches: up to 5 LLM-suggested variants go through 1–3.

Errors: 400 invalid request, 502 invalid LLM answer, 503 OpenAI unavailable. `GET /health` checks
PostgreSQL and Chroma only. Logging is set up by `alembic.ini` (app: INFO); never log secrets.

## Layers (`src/location_mapper`)

- `api/`: routes, request and response schemas, error bodies. No business logic.
- `services/`: matching and data loading. No FastAPI.
- `repositories/`: all SQL. Functions take a connection, the caller owns the transaction.
- `llm/`: prompts, answer models, model calls. `vectorstore/`: Chroma client.
- `loaders/`: CSV parsing. `domain/`: plain dataclasses, no imports from other layers.
- `dependencies.py` wires the objects; services get them as arguments, so tests pass fakes.

The app does not read the `country` table yet; keep it. City vectors are loaded from the CSV into
`chroma_collection` (`config.toml`): rename it when the embedding model or `to_document` changes.

## Paid commands

These call OpenAI; ask the user before running one:

- `POST /api/locations/match` on a running app;
- `POST /admin/api/vector-db/load/cities`: embeddings for all 48,059 cities;
- `uv run python scripts/evaluate.py` (app running, data loaded);
- `uv run --env-file .env python scripts/evaluate_langsmith.py` (databases up, data loaded).

Run an evaluation (`tests/evaluation/README.md`) after changing prompts, models or their parameters,
city document text, candidate search or answer processing: unit tests do not measure match quality.

## Rules

- New behaviour comes with a test (`tests/unit`, `tests/integration`).
- `.env` is never committed or read; new variables go to `.env.example` without secret values.
- Before a commit `.githooks/pre-commit` checks that no `.env` is staged, formats the staged files,
  runs `ruff`, `mypy`, unit tests; `*.py`, `pyproject.toml`, `uv.lock` must be fully staged.
- Before a push `.githooks/pre-push` runs integration tests (Docker). No `--no-verify`: fix causes.
