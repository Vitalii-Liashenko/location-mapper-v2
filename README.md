# location-mapper-v2

Зіставляє довільні назви локацій з містами (навчальний проєкт, Python-порт Java-сервісу).

Запит проходить так: векторний пошук top-3 у Chroma → вибір LLM → дані міст із PostgreSQL.
План: [MIGRATION_PLAN.md](MIGRATION_PLAN.md), кроки: [MIGRATION_CHECKLIST.md](MIGRATION_CHECKLIST.md).

## Що потрібно

- Docker з Compose;
- ключ OpenAI;
- для запуску без Docker: [uv](https://docs.astral.sh/uv/) (Python 3.13+ він встановить сам).

Спершу створіть `.env` і впишіть `OPENAI_API_KEY` та `ADMIN_API_KEY` (довільний довгий рядок):

```bash
cp .env.example .env
```

## Запуск у Docker

```bash
docker compose --profile app up -d --build
```

Піднімаються PostgreSQL, Chroma і застосунок на http://localhost:8082/docs.
Після зміни коду повторіть команду. Зупинка: `docker compose --profile app down`.

## Запуск для розробки

```bash
uv sync
git config core.hooksPath .githooks   # pre-commit: без .env, формат, lint, типи, тести
docker compose up -d                  # лише бази
uv run location-mapper                # застосовує міграції, далі http://localhost:8082/docs
```

## Завантаження даних

Один раз після першого запуску (дані лишаються у volume). Admin-ендпоінти вимагають заголовок
`X-Admin-Api-Key`; без `ADMIN_API_KEY` у конфігурації вони відповідають 403.

```bash
read -rs ADMIN_API_KEY   # вставте значення з .env
curl -X POST -H "X-Admin-Api-Key: $ADMIN_API_KEY" http://localhost:8082/admin/api/sql-db/load/countries
curl -X POST -H "X-Admin-Api-Key: $ADMIN_API_KEY" http://localhost:8082/admin/api/sql-db/load/cities
curl -X POST -H "X-Admin-Api-Key: $ADMIN_API_KEY" http://localhost:8082/admin/api/vector-db/load/cities
```

Кожен повертає 201. Останній рахує embeddings для 48 059 міст: це платний виклик OpenAI
і триває кілька хвилин. Повторне завантаження не створює дублікатів, але платиться знову.

## Приклад запиту

```bash
curl -X POST http://localhost:8082/api/locations/match \
  -H 'Content-Type: application/json' \
  -d '{"location": {"locationName": "The Big Apple"}, "options": {"doYourBest": true}}'
```

`countryIso2Code` у `location` необов'язковий. Якщо його передано, пошук обмежується містами
цієї країни. З `doYourBest` модель пропонує варіанти, коли звичайний пошук нічого не знайшов.

## Конфігурація

Несекретні налаштування лежать у `config.toml`, секрети в `.env`.
Пріоритет: змінна середовища, потім `.env`, потім `config.toml`.

| Налаштування | За замовчуванням | Призначення |
|---|---|---|
| `app_host`, `app_port` | `127.0.0.1`, `8082` | Адреса застосунку |
| `db_host`, `db_port`, `db_name` | `localhost`, `5433`, `location_mapper` | PostgreSQL |
| `chroma_url` | `http://localhost:8002` | Chroma |
| `chat_model` | `gpt-4o-mini` | Модель чату |
| `chat_temperature`, `chat_max_tokens`, `chat_timeout_seconds` | `0.2`, `2000`, `60` | Параметри чату |
| `embedding_model` | `text-embedding-3-small` | Модель embeddings; після зміни завантажте вектори в нову колекцію |
| `countries_csv_path`, `cities_csv_path` | `data/…` | CSV з даними |
| `DB_USERNAME`, `DB_PASSWORD`, `OPENAI_API_KEY`, `ADMIN_API_KEY` | немає | Лише `.env` або середовище |

PostgreSQL слухає порт 5433, Chroma 8002, щоб не конфліктувати з Java-версією. У Compose
порти можна змінити через `APP_PUBLISH_PORT`, `POSTGRES_PUBLISH_PORT`, `CHROMA_PUBLISH_PORT`.
Адреси баз усередині Compose задані в `docker-compose.yml` і не залежать від `.env`.

Compose публікує застосунок лише на `127.0.0.1`: ключ передається без TLS.

## Перевірки

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest   # інтеграційні тести потребують Docker
```

Порівняння з еталоном Java (застосунок запущений, дані завантажені, викликає OpenAI):

```bash
uv run python scripts/compare_baseline.py
```

Результат: [tests/evaluation/report.md](tests/evaluation/report.md).
