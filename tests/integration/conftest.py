from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine
from testcontainers.community.postgres import PostgresContainer

ALEMBIC_INI = Path(__file__).parents[2] / "alembic.ini"


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """Один контейнер PostgreSQL на весь прогін; база спочатку порожня."""
    with PostgresContainer("postgres:15", driver="psycopg") as postgres:
        engine = create_engine(postgres.get_connection_url())
        yield engine
        engine.dispose()


@pytest.fixture
def alembic_config(engine: Engine) -> Config:
    config = Config(ALEMBIC_INI)
    config.attributes["url"] = engine.url
    return config


@pytest.fixture
def migrated_engine(engine: Engine, alembic_config: Config) -> Iterator[Engine]:
    """База зі схемою; після тесту схема видаляється разом із даними."""
    command.upgrade(alembic_config, "head")
    yield engine
    command.downgrade(alembic_config, "base")
