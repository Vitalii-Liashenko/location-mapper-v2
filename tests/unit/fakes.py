from typing import Any

from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore


class FakeStore(InMemoryVectorStore):
    """InMemoryVectorStore з фільтром за metadata у форматі Chroma (словник)."""

    def similarity_search(
        self, query: str, k: int = 4, filter: dict[str, str] | None = None, **kwargs: Any
    ) -> list[Document]:
        def matches(document: Document) -> bool:
            return all(document.metadata.get(key) == value for key, value in (filter or {}).items())

        return super().similarity_search(query, k, filter=matches)
