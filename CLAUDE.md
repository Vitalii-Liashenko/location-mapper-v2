# location-mapper-v2

Python-порт Java-сервісу location-mapper: зіставляє довільні назви локацій з містами.
План: `MIGRATION_PLAN.md`, порядок кроків і перевірки: `MIGRATION_CHECKLIST.md`.
Java-проєкт `C:\work\location-mapper` є еталоном поведінки і доступний лише для читання.

## Команди

```bash
uv sync
git config core.hooksPath .githooks    # один раз після клонування
docker compose up -d                   # PostgreSQL 5433, Chroma 8002
uv run alembic upgrade head            # схема БД без запуску застосунку
uv run location-mapper                 # міграції + http://localhost:8082/docs
uv run ruff format .
uv run ruff check .
uv run mypy
uv run pytest
```

## Правила

- Нова поведінка йде разом із тестом (`tests/unit`, `tests/integration`).
- `.env` не комітиться і не читається; нові змінні додаються в `.env.example` без значень секретів.
- Перед комітом `.githooks/pre-commit` перевіряє відсутність `.env`, форматує staged-файли та
  запускає `ruff`, `mypy`, `pytest`. Не обходити через `--no-verify`, а виправляти причину.
- Зміни в `*.py`, `pyproject.toml`, `uv.lock` мають бути staged повністю, інакше хук відмовить.
