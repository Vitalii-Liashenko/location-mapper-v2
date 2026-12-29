from collections.abc import Iterable
from dataclasses import asdict

from sqlalchemy import Connection, text

from location_mapper.domain.models import Country
from location_mapper.repositories.batching import execute_in_batches

UPSERT = text("""
    INSERT INTO country (name, iso_2_code)
    VALUES (:name, :iso2_code)
    ON CONFLICT (iso_2_code) DO UPDATE SET
        name = EXCLUDED.name
""")


def save_countries(connection: Connection, countries: Iterable[Country]) -> None:
    execute_in_batches(connection, UPSERT, (asdict(country) for country in countries))
