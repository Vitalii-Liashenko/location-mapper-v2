from collections.abc import Iterable
from functools import lru_cache

from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from sqlalchemy import Engine, create_engine

from location_mapper.config import get_settings
from location_mapper.domain.models import City
from location_mapper.llm.chains import create_chat_model
from location_mapper.repositories import cities as city_repository
from location_mapper.repositories import health as health_repository
from location_mapper.services.data_loading import DataLoadingService
from location_mapper.services.embedding import VectorLoadingService
from location_mapper.services.health import HealthChecks
from location_mapper.services.matching import MatchingService
from location_mapper.vectorstore.chroma import create_vector_store, ping


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().database_url)


def get_vector_store() -> Chroma:
    settings = get_settings()
    embeddings = OpenAIEmbeddings(
        model=settings.embedding_model, openai_api_key=settings.openai_api_key
    )
    return create_vector_store(settings.chroma_url, settings.chroma_collection, embeddings)


def find_cities(ids: Iterable[int]) -> dict[int, City]:
    with get_engine().connect() as connection:
        return city_repository.get_cities_by_ids(connection, ids)


def find_cities_by_name(name: str, country_iso2_code: str | None, limit: int) -> list[City]:
    with get_engine().connect() as connection:
        return city_repository.find_cities_by_name(connection, name, country_iso2_code, limit)


def ping_postgres() -> None:
    with get_engine().connect() as connection:
        health_repository.ping(connection)


def get_health_checks() -> HealthChecks:
    # Built without the embeddings client: the check must not depend on OpenAI
    return {"postgres": ping_postgres, "chroma": lambda: ping(get_settings().chroma_url)}


@lru_cache
def get_matching_service() -> MatchingService:
    return MatchingService(
        get_vector_store(), create_chat_model(get_settings()), find_cities, find_cities_by_name
    )


def get_data_loading_service() -> DataLoadingService:
    settings = get_settings()
    return DataLoadingService(get_engine(), settings.countries_csv_path, settings.cities_csv_path)


def get_vector_loading_service() -> VectorLoadingService:
    return VectorLoadingService(get_vector_store(), get_settings().cities_csv_path)
