from functools import lru_cache

from sqlalchemy import Engine, create_engine

from location_mapper.config import get_settings
from location_mapper.services.data_loading import DataLoadingService


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().database_url)


def get_data_loading_service() -> DataLoadingService:
    settings = get_settings()
    return DataLoadingService(get_engine(), settings.countries_csv_path, settings.cities_csv_path)
