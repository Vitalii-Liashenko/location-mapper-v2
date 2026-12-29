# location-mapper-v2

Python-версія location-mapper (навчальний проєкт).
План: [MIGRATION_PLAN.md](MIGRATION_PLAN.md), кроки: [MIGRATION_CHECKLIST.md](MIGRATION_CHECKLIST.md).

## Запуск

```bash
uv sync
git config core.hooksPath .githooks   # pre-commit: без .env, формат, lint, типи, тести
docker compose up -d
uv run alembic upgrade head
uv run location-mapper      # http://localhost:8082/docs
```

## Перевірки

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest   # інтеграційні тести потребують Docker
```

PostgreSQL слухає порт 5433, Chroma 8002, щоб не конфліктувати з Java-версією.

Несекретні налаштування лежать у `config.toml`, секрети в `.env` (зразок у `.env.example`).
Змінна середовища перекриває значення з файлу.
