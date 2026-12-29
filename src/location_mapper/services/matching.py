from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore

TOP_K = 3


def build_query(location_name: str, country_iso2_code: str | None = None) -> str:
    query = f"Location '{location_name}'"
    if country_iso2_code:
        query += f" in country '{country_iso2_code}'"
    return query


def find_candidates(
    store: VectorStore, location_name: str, country_iso2_code: str | None = None
) -> list[Document]:
    """Top-3 документи міст без порога схожості.

    Як і в Java-версії, код країни лише додається в текст запиту, а не фільтрує пошук.
    """
    return store.similarity_search(build_query(location_name, country_iso2_code), k=TOP_K)
