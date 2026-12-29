import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.vectorstores import InMemoryVectorStore

from location_mapper.services.matching import build_query, find_candidates


@pytest.mark.parametrize(
    ("country", "expected"),
    [(None, "Location 'Kyiv'"), ("UA", "Location 'Kyiv' in country 'UA'")],
)
def test_query_matches_java_format(country: str | None, expected: str) -> None:
    assert build_query("Kyiv", country) == expected


def test_search_returns_three_closest_documents() -> None:
    store = InMemoryVectorStore(DeterministicFakeEmbedding(size=8))
    store.add_texts(["Location 'Kyiv'", "Lviv", "Odesa", "Dnipro"])

    candidates = find_candidates(store, "Kyiv")

    assert len(candidates) == 3
    assert candidates[0].page_content == "Location 'Kyiv'"
