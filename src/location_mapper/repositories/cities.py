from collections.abc import Iterable
from dataclasses import asdict

from sqlalchemy import Connection, bindparam, text

from location_mapper.domain.models import City
from location_mapper.repositories.batching import execute_in_batches

UPSERT = text("""
    INSERT INTO city (id, name, name_ascii, country_iso_2_code, lat, lng)
    VALUES (:id, :name, :name_ascii, :country_iso2_code, :lat, :lng)
    ON CONFLICT (id) DO UPDATE SET
        name = EXCLUDED.name,
        name_ascii = EXCLUDED.name_ascii,
        country_iso_2_code = EXCLUDED.country_iso_2_code,
        lat = EXCLUDED.lat,
        lng = EXCLUDED.lng
""")

SELECT_BY_IDS = text("""
    SELECT id, name, name_ascii, country_iso_2_code AS country_iso2_code, lat, lng
    FROM city
    WHERE id IN :ids
""").bindparams(bindparam("ids", expanding=True))


def save_cities(connection: Connection, cities: Iterable[City]) -> None:
    execute_in_batches(connection, UPSERT, (asdict(city) for city in cities))


def get_cities_by_ids(connection: Connection, ids: Iterable[int]) -> dict[int, City]:
    """Cities by ID; IDs that are not in the database are absent from the result."""
    rows = connection.execute(SELECT_BY_IDS, {"ids": list(ids)})
    return {row.id: City(**row._asdict()) for row in rows}
