from urllib.parse import urlsplit

import chromadb
from chromadb.api import ClientAPI
from chromadb.api.models.Collection import Collection
from chromadb.config import Settings as ChromaSettings
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings

COLLECTION_NAME = "location_cities"


def create_client(url: str) -> ClientAPI:
    parts = urlsplit(url)
    if not parts.hostname:
        raise ValueError(f"Invalid Chroma URL: {url}")
    ssl = parts.scheme == "https"
    return chromadb.HttpClient(
        host=parts.hostname,
        port=parts.port or (443 if ssl else 80),
        ssl=ssl,
        settings=ChromaSettings(anonymized_telemetry=False),
    )


def ensure_collection(client: ClientAPI) -> Collection:
    # The app computes embeddings, so Chroma's built-in function is not needed
    return client.get_or_create_collection(COLLECTION_NAME, embedding_function=None)


def create_vector_store(url: str, embeddings: Embeddings) -> Chroma:
    return Chroma(
        client=create_client(url),
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
    )
