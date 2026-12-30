import logging
from pathlib import Path

from sqlalchemy import Engine

from location_mapper.loaders.csv_parsers import parse_cities, parse_countries, read_csv
from location_mapper.repositories.cities import save_cities
from location_mapper.repositories.countries import save_countries

logger = logging.getLogger(__name__)


class DataLoadingService:
    """Loads countries and cities from CSV into PostgreSQL, one transaction per file."""

    def __init__(self, engine: Engine, countries_path: Path, cities_path: Path) -> None:
        self._engine = engine
        self._countries_path = countries_path
        self._cities_path = cities_path

    def load_countries(self) -> None:
        countries = read_csv(self._countries_path, parse_countries)
        with self._engine.begin() as connection:
            save_countries(connection, countries)
        logger.info("Loaded %d countries from %s", len(countries), self._countries_path)

    def load_cities(self) -> None:
        cities = read_csv(self._cities_path, parse_cities)
        with self._engine.begin() as connection:
            save_cities(connection, cities)
        logger.info("Loaded %d cities from %s", len(cities), self._cities_path)
