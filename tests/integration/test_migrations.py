from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect


def test_upgrade_and_downgrade_on_empty_database(engine: Engine, alembic_config: Config) -> None:
    command.upgrade(alembic_config, "head")

    schema = inspect(engine)
    assert {"country", "city"} <= set(schema.get_table_names())
    assert {index["name"] for index in schema.get_indexes("country")} == {"idx_country_name"}
    assert {index["name"] for index in schema.get_indexes("city")} == {
        "idx_city_country",
        "idx_city_name_ascii",
    }
    assert schema.get_foreign_keys("city") == []

    command.downgrade(alembic_config, "base")

    assert inspect(engine).get_table_names() == ["alembic_version"]
