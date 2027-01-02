# location-mapper

Maps free-form location names to cities.

A request goes through: exact name search in PostgreSQL and top-5 vector search in Chroma →
LLM choice → city data from PostgreSQL.

## Requirements

- Docker with Compose;
- an OpenAI API key;
- to run without Docker: [uv](https://docs.astral.sh/uv/) (it installs Python 3.13+ itself).

First create `.env` and set `OPENAI_API_KEY`:

```bash
cp .env.example .env
```

## Running in Docker

```bash
docker compose --profile app up -d --build
```

This starts PostgreSQL, Chroma and the app at http://localhost:8082/docs.
Repeat the command after changing the code. To stop: `docker compose --profile app down`.

## Running for development

```bash
uv sync
git config core.hooksPath .githooks   # hooks: checks before commit and push
docker compose up -d                  # databases only
uv run location-mapper                # applies migrations, then http://localhost:8082/docs
```

## Tracing with LangSmith

Optional and off by default. Set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` in `.env`
(the other `LANGSMITH_*` variables are in `.env.example`; `LANGSMITH_ENDPOINT` must match the
region of your account). LangSmith reads them from the process environment, not from `.env`, so start the app with:

```bash
uv run --env-file .env location-mapper
```

Docker Compose passes them to the container itself. Each match request becomes one `match_location`
trace with the candidate search and the model calls. Location names, prompts and model answers are
sent to LangSmith.

## Loading data

Once after the first start (the data stays in the volumes):

```bash
curl -X POST http://localhost:8082/admin/api/sql-db/load/countries
curl -X POST http://localhost:8082/admin/api/sql-db/load/cities
curl -X POST http://localhost:8082/admin/api/vector-db/load/cities
```

Each returns 201. The last one computes embeddings for 48,059 cities: it is a paid OpenAI call
and takes a few minutes. Loading again creates no duplicates, but is paid again.

The vectors go into the collection named by `chroma_collection`. After an update that changes the
name, load the cities into PostgreSQL and the vectors again: until then the vector search finds
nothing. The previous collection is not deleted.

## Example request

```bash
curl -X POST http://localhost:8082/api/locations/match \
  -H 'Content-Type: application/json' \
  -d '{"location": {"locationName": "The Big Apple"}, "options": {"doYourBest": true}}'
```

`countryIso2Code` in `location` is optional. When given, the search is limited to the cities of
that country. With `doYourBest` the model suggests variants when the regular search finds nothing.
Each match has `adminName` (region) and `population`; either is `null` when the data has none.

Errors share one body format (`timestamp`, `status`, `error`, `path`):

- 400: the request is invalid;
- 502: the model gave an invalid answer twice;
- 503: OpenAI is unavailable (timeout, network, rate limit, server error).

## Health and logs

`GET /health` checks PostgreSQL and Chroma, without calling OpenAI:

```bash
curl http://localhost:8082/health
# {"status":"ok","checks":{"postgres":"ok","chroma":"ok"}}
```

It answers 200 when both are available, otherwise 503 with `unavailable` next to the failed one.
In Docker Compose it is the healthcheck of the app (`docker compose --profile app ps`).

The app logs to stderr, its own messages from INFO and libraries from WARNING (see `alembic.ini`).

## Configuration

Non-secret settings are in `config.toml`, secrets in `.env`.
Priority: environment variable, then `.env`, then `config.toml`.

| Setting | Default | Purpose |
|---|---|---|
| `app_host`, `app_port` | `127.0.0.1`, `8082` | App address |
| `db_host`, `db_port`, `db_name` | `127.0.0.1`, `5433`, `location_mapper` | PostgreSQL |
| `chroma_url` | `http://127.0.0.1:8002` | Chroma |
| `chroma_collection` | `location_cities_v2` | Collection of the city vectors |
| `chat_model` | `gpt-4o-mini` | Chat model |
| `chat_temperature`, `chat_max_tokens`, `chat_timeout_seconds` | `0.2`, `2000`, `60` | Chat parameters |
| `embedding_model` | `text-embedding-3-small` | Embedding model; after changing it, change `chroma_collection` and load the vectors |
| `countries_csv_path`, `cities_csv_path` | `data/…` | CSV data files |
| `DB_USERNAME`, `DB_PASSWORD`, `OPENAI_API_KEY` | none | `.env` or environment only |

PostgreSQL listens on port 5433 and Chroma on 8002, to avoid clashing with default installations.
Both are published on `127.0.0.1` only, so other machines cannot reach them. Use that address
rather than `localhost` to connect: on Windows `localhost` tries `::1` first and waits two seconds.
In Compose the published ports can be changed with `APP_PUBLISH_PORT`, `POSTGRES_PUBLISH_PORT`,
`CHROMA_PUBLISH_PORT`. Database addresses inside Compose are set in `docker-compose.yml` and do
not depend on `.env`.

The admin endpoints are deliberately unprotected: this is a learning project and authentication
would be an unnecessary complication. That is why the app listens on `127.0.0.1` only, and it
should not be exposed to a network.

## Checks

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest   # integration tests need Docker
```

The pre-commit hook checks that no `.env` is staged, formats the code and runs lint, types and the
unit tests, so it works without Docker. The pre-push hook runs the integration tests. CI runs all
of them.

To check the matching quality on sample requests (the app is running, the data is loaded, calls
OpenAI), see [tests/evaluation](tests/evaluation/README.md):

```bash
uv run python scripts/evaluate.py
```
