from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine
from testcontainers.community.postgres import PostgresContainer
from testcontainers.core.container import DockerContainer
from testcontainers.core.wait_strategies import HttpWaitStrategy

ALEMBIC_INI = Path(__file__).parents[2] / "alembic.ini"
# The same image as in docker-compose.yml
CHROMA_IMAGE = "chromadb/chroma:1.5.9"


@pytest.fixture(scope="session")
def chroma_url() -> Iterator[str]:
    container = (
        DockerContainer(CHROMA_IMAGE)
        .with_exposed_ports(8000)
        .waiting_for(HttpWaitStrategy(8000, "/api/v2/heartbeat"))
    )
    with container:
        yield f"http://{container.get_container_host_ip()}:{container.get_exposed_port(8000)}"


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """One PostgreSQL container for the whole run; the database starts empty."""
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
    """Database with the schema; after the test the schema is dropped together with the data."""
    command.upgrade(alembic_config, "head")
    yield engine
    command.downgrade(alembic_config, "base")
