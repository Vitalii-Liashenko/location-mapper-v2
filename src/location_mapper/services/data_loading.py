import logging
from collections.abc import Callable, Iterable
from pathlib import Path

from sqlalchemy import Engine

from location_mapper.loaders.csv_parsers import parse_cities, parse_countries
from location_mapper.repositories.cities import save_cities
from location_mapper.repositories.countries import save_countries

logger = logging.getLogger(__name__)


class DataLoadingService:
    """Завантажує країни та міста з CSV у PostgreSQL; кожен файл однією транзакцією."""

    def __init__(self, engine: Engine, countries_path: Path, cities_path: Path) -> None:
        self._engine = engine
        self._countries_path = countries_path
        self._cities_path = cities_path

    def load_countries(self) -> None:
        countries = _read(self._countries_path, parse_countries)
        with self._engine.begin() as connection:
            save_countries(connection, countries)
        logger.info("Loaded %d countries from %s", len(countries), self._countries_path)

    def load_cities(self) -> None:
        cities = _read(self._cities_path, parse_cities)
        with self._engine.begin() as connection:
            save_cities(connection, cities)
        logger.info("Loaded %d cities from %s", len(cities), self._cities_path)


def _read[T](path: Path, parse: Callable[[Iterable[str]], list[T]]) -> list[T]:
    # utf-8-sig прибирає BOM, якщо він є
    with path.open(encoding="utf-8-sig", newline="") as file:
        records = parse(file)
    if not records:
        raise ValueError(f"{path} is empty or contains no data rows")
    return records
