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
    """Документ міста для векторної БД; ID = `city_id`, щоб повторне завантаження не дублювало."""
    # Текст повторює Java-версію разом із toString() запису Country, де name завжди null
    text = (
        f"id={city.id}, name={city.name}, nameAscii={city.name_ascii}, "
        f"country=Country[name=null, iso2Code={city.country_iso2_code}]"
    )
    return Document(
        id=str(city.id),
        page_content=text,
        metadata={COUNTRY_CODE_METADATA_KEY: city.country_iso2_code},
    )


class VectorLoadingService:
    """Завантажує міста з CSV (не з PostgreSQL) у векторну БД батчами по 100."""

    def __init__(self, store: VectorStore, cities_path: Path) -> None:
        self._store = store
        self._cities_path = cities_path

    def load_cities(self) -> None:
        cities = read_csv(self._cities_path, parse_cities)
        for batch in batched(cities, BATCH_SIZE, strict=False):
            self._store.add_documents([to_document(city) for city in batch])
        logger.info("Loaded %d city documents from %s", len(cities), self._cities_path)
