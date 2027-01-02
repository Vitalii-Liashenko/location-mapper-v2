from urllib.parse import urlsplit

import chromadb
from chromadb.api import ClientAPI
from chromadb.config import Settings as ChromaSettings
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings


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


def ping(url: str) -> None:
    """Raises when the server cannot be reached."""
    create_client(url).heartbeat()


def create_vector_store(url: str, collection_name: str, embeddings: Embeddings) -> Chroma:
    return Chroma(
        client=create_client(url),
        collection_name=collection_name,
        embedding_function=embeddings,
    )
