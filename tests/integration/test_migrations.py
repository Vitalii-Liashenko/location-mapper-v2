from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, inspect
from testcontainers.community.postgres import PostgresContainer

ALEMBIC_INI = Path(__file__).parents[2] / "alembic.ini"


@pytest.fixture
def engine() -> Iterator[Engine]:
    with PostgresContainer("postgres:15", driver="psycopg") as postgres:
        engine = create_engine(postgres.get_connection_url())
        yield engine
        engine.dispose()


def test_upgrade_and_downgrade_on_empty_database(engine: Engine) -> None:
    config = Config(ALEMBIC_INI)
    config.attributes["url"] = engine.url

    command.upgrade(config, "head")

    schema = inspect(engine)
    assert {"country", "city"} <= set(schema.get_table_names())
    assert {index["name"] for index in schema.get_indexes("country")} == {"idx_country_name"}
    assert {index["name"] for index in schema.get_indexes("city")} == {
        "idx_city_country",
        "idx_city_name_ascii",
    }
    assert schema.get_foreign_keys("city") == []

    command.downgrade(config, "base")

    assert inspect(engine).get_table_names() == ["alembic_version"]
