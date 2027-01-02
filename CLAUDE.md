# location-mapper

A service that maps free-form location names to cities.

## Commands

```bash
uv sync
git config core.hooksPath .githooks    # once after cloning
docker compose up -d                   # PostgreSQL 5433, Chroma 8002
uv run alembic upgrade head            # database schema without starting the app
uv run location-mapper                 # migrations + http://localhost:8082/docs
uv run ruff format .
uv run ruff check .
uv run mypy
uv run pytest
```

## Rules

- New behaviour comes with a test (`tests/unit`, `tests/integration`).
- `.env` is never committed or read; new variables go to `.env.example` without secret values.
- Before a commit `.githooks/pre-commit` checks that no `.env` is staged, formats the staged files
  and runs `ruff`, `mypy`, unit tests. Before a push `.githooks/pre-push` runs the integration
  tests (needs Docker). Do not bypass either with `--no-verify`; fix the cause.
- Changes in `*.py`, `pyproject.toml`, `uv.lock` must be fully staged, otherwise the hook refuses.
