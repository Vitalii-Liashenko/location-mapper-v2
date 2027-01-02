import logging
from collections.abc import Iterator
from pathlib import Path

import pytest
import uvicorn
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect

from location_mapper.config import get_settings
from location_mapper.main import run


@pytest.fixture
def settings_for_container(engine: Engine, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """App settings point to the test database."""
    url = engine.url
    monkeypatch.chdir(Path(__file__).parents[2])
    monkeypatch.setenv("DB_HOST", str(url.host))
    monkeypatch.setenv("DB_PORT", str(url.port))
    monkeypatch.setenv("DB_NAME", str(url.database))
    monkeypatch.setenv("DB_USERNAME", str(url.username))
    monkeypatch.setenv("DB_PASSWORD", str(url.password))
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_run_migrates_database_before_serving(
    engine: Engine,
    alembic_config: Config,
    settings_for_container: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tables_at_server_start: list[str] = []
    monkeypatch.setattr(
        uvicorn,
        "run",
        lambda *args, **kwargs: tables_at_server_start.extend(inspect(engine).get_table_names()),
    )

    try:
        run()
        assert {"country", "city"} <= set(tables_at_server_start)
    finally:
        command.downgrade(alembic_config, "base")


def test_app_logs_info_after_the_migrations(
    alembic_config: Config,
    settings_for_container: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(uvicorn, "run", lambda *args, **kwargs: None)
    logging.getLogger("location_mapper").setLevel(logging.NOTSET)

    try:
        run()
        logging.getLogger("location_mapper.services").info("visible message")
        assert "visible message" in capsys.readouterr().err
    finally:
        command.downgrade(alembic_config, "base")
