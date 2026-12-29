from functools import lru_cache

from langchain_openai import OpenAIEmbeddings
from sqlalchemy import Engine, create_engine

from location_mapper.config import get_settings
from location_mapper.services.data_loading import DataLoadingService
from location_mapper.services.embedding import VectorLoadingService
from location_mapper.vectorstore.chroma import create_vector_store


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().database_url)


def get_data_loading_service() -> DataLoadingService:
    settings = get_settings()
    return DataLoadingService(get_engine(), settings.countries_csv_path, settings.cities_csv_path)


def get_vector_loading_service() -> VectorLoadingService:
    settings = get_settings()
    embeddings = OpenAIEmbeddings(
        model=settings.embedding_model, openai_api_key=settings.openai_api_key
    )
    store = create_vector_store(settings.chroma_url, embeddings)
    return VectorLoadingService(store, settings.cities_csv_path)
