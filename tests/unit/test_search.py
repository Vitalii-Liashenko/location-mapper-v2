import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.vectorstores import InMemoryVectorStore

from location_mapper.domain.models import City
from location_mapper.services.embedding import to_document
from location_mapper.services.matching import (
    EXACT_MATCH_LIMIT,
    TOP_K,
    build_query,
    find_candidates,
)


def no_names(name: str, country_iso2_code: str | None, limit: int) -> list[City]:
    return []


@pytest.mark.parametrize(
    ("country", "expected"),
    [(None, "Location 'Kyiv'"), ("UA", "Location 'Kyiv' in country 'UA'")],
)
def test_query_names_the_location_and_country(country: str | None, expected: str) -> None:
    assert build_query("Kyiv", country) == expected


def test_search_returns_top_k_closest_documents() -> None:
    store = InMemoryVectorStore(DeterministicFakeEmbedding(size=8))
    store.add_texts(["Location 'Kyiv'", *(f"City {number}" for number in range(TOP_K))])

    candidates = find_candidates(store, no_names, "Kyiv")

    assert len(candidates) == TOP_K
    assert candidates[0].page_content == "Location 'Kyiv'"


def test_exact_matches_come_first_and_are_not_repeated() -> None:
    named = [City(number, "Kyiv", "Kyiv", "UA", "0", "0") for number in (1, 2)]
    store = InMemoryVectorStore(DeterministicFakeEmbedding(size=8))
    store.add_texts(["Kyiv", "Lviv"], ids=["2", "3"])
    requests: list[tuple[str, str | None, int]] = []

    def find_by_name(name: str, country_iso2_code: str | None, limit: int) -> list[City]:
        requests.append((name, country_iso2_code, limit))
        return named

    candidates = find_candidates(store, find_by_name, "Kyiv")

    assert [document.id for document in candidates] == ["1", "2", "3"]
    assert candidates[:2] == [to_document(city) for city in named]
    assert requests == [("Kyiv", None, EXACT_MATCH_LIMIT)]
