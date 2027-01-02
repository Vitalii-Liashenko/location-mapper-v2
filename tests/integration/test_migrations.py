from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect, text


def test_upgrade_and_downgrade_on_empty_database(engine: Engine, alembic_config: Config) -> None:
    command.upgrade(alembic_config, "head")

    schema = inspect(engine)
    assert {"country", "city"} <= set(schema.get_table_names())
    assert {index["name"] for index in schema.get_indexes("country")} == {"idx_country_name"}
    # The inspector does not report indexes on expressions reliably, the catalog does
    with engine.connect() as connection:
        query = text("SELECT indexname FROM pg_indexes WHERE tablename = 'city'")
        indexes = set(connection.execute(query).scalars())
    assert indexes == {
        "city_pkey",
        "idx_city_country",
        "idx_city_name_lower",
        "idx_city_name_ascii_lower",
    }
    assert schema.get_foreign_keys("city") == []

    command.downgrade(alembic_config, "base")

    assert inspect(engine).get_table_names() == ["alembic_version"]
