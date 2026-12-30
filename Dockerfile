FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.9.26 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never
WORKDIR /app

# Dependencies go in a separate layer, so code changes do not reinstall them
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project

COPY src src
COPY migrations migrations
COPY data data
COPY alembic.ini config.toml ./
RUN uv sync --locked --no-dev

RUN useradd --create-home app
USER app
EXPOSE 8082
# Paths in the config are relative, so the app starts from /app
CMD ["/app/.venv/bin/location-mapper"]
