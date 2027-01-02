from collections.abc import Iterable
from dataclasses import asdict

from sqlalchemy import Connection, bindparam, text

from location_mapper.domain.models import City
from location_mapper.repositories.batching import execute_in_batches

UPSERT = text("""
    INSERT INTO city (
        id, name, name_ascii, country_iso_2_code, lat, lng, admin_name, population
    )
    VALUES (
        :id, :name, :name_ascii, :country_iso2_code, :lat, :lng, :admin_name, :population
    )
    ON CONFLICT (id) DO UPDATE SET
        name = EXCLUDED.name,
        name_ascii = EXCLUDED.name_ascii,
        country_iso_2_code = EXCLUDED.country_iso_2_code,
        lat = EXCLUDED.lat,
        lng = EXCLUDED.lng,
        admin_name = EXCLUDED.admin_name,
        population = EXCLUDED.population
""")

# Named as the fields of `City`
COLUMNS = (
    "id, name, name_ascii, country_iso_2_code AS country_iso2_code, lat, lng, "
    "admin_name, population"
)

SELECT_BY_IDS = text(f"""
    SELECT {COLUMNS}
    FROM city
    WHERE id IN :ids
""").bindparams(bindparam("ids", expanding=True))


# Each condition matches an index on the expression: see migration 003
NAME_QUERY = """
    SELECT {columns}
    FROM city
    WHERE (lower(name) = lower(:name) OR lower(name_ascii) = lower(:name)){country_filter}
    ORDER BY id
    LIMIT :limit
"""
SELECT_BY_NAME = text(NAME_QUERY.format(columns=COLUMNS, country_filter=""))
SELECT_BY_NAME_AND_COUNTRY = text(
    NAME_QUERY.format(columns=COLUMNS, country_filter=" AND country_iso_2_code = :country")
)


def save_cities(connection: Connection, cities: Iterable[City]) -> None:
    execute_in_batches(connection, UPSERT, (asdict(city) for city in cities))


def get_cities_by_ids(connection: Connection, ids: Iterable[int]) -> dict[int, City]:
    """Cities by ID; IDs that are not in the database are absent from the result."""
    rows = connection.execute(SELECT_BY_IDS, {"ids": list(ids)})
    return {row.id: City(**row._asdict()) for row in rows}


def find_cities_by_name(
    connection: Connection, name: str, country_iso2_code: str | None, limit: int
) -> list[City]:
    """Cities whose `name` or `name_ascii` is `name`, ignoring case; at most `limit`, by ID."""
    # PostgreSQL text cannot hold NUL: no city has such a name, and the query would fail
    if "\0" in name + (country_iso2_code or ""):
        return []
    parameters: dict[str, object] = {"name": name.strip(), "limit": limit}
    statement = SELECT_BY_NAME
    if country_iso2_code:
        statement = SELECT_BY_NAME_AND_COUNTRY
        # Codes in the table are upper case
        parameters["country"] = country_iso2_code.upper()
    return [City(**row._asdict()) for row in connection.execute(statement, parameters)]
