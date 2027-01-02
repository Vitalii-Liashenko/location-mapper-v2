import logging
from itertools import batched
from pathlib import Path

from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore

from location_mapper.domain.models import City
from location_mapper.loaders.csv_parsers import parse_cities, read_csv

logger = logging.getLogger(__name__)

BATCH_SIZE = 100

COUNTRY_CODE_METADATA_KEY = "countryIso2Code"


def to_document(city: City) -> Document:
    """City document for the vector store; ID = `city_id`, so reloading creates no duplicates."""
    fields = [
        f"id={city.id}",
        f"name={city.name}",
        f"nameAscii={city.name_ascii}",
        f"region={city.admin_name}" if city.admin_name else None,
        f"country={city.country_iso2_code}",
        f"population={city.population}" if city.population is not None else None,
    ]
    return Document(
        id=str(city.id),
        page_content=", ".join(field for field in fields if field),
        metadata={COUNTRY_CODE_METADATA_KEY: city.country_iso2_code},
    )


class VectorLoadingService:
    """Loads cities from CSV (not from PostgreSQL) into the vector store in batches of 100."""

    def __init__(self, store: VectorStore, cities_path: Path) -> None:
        self._store = store
        self._cities_path = cities_path

    def load_cities(self) -> None:
        cities = read_csv(self._cities_path, parse_cities)
        for batch in batched(cities, BATCH_SIZE, strict=False):
            self._store.add_documents([to_document(city) for city in batch])
        logger.info("Loaded %d city documents from %s", len(cities), self._cities_path)
