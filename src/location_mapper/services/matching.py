import logging
from collections.abc import Callable, Iterable
from typing import Any

from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.vectorstores import VectorStore
from langsmith import traceable

from location_mapper.domain.models import City, MatchedCity
from location_mapper.llm.chains import ask
from location_mapper.llm.models import CityMatch, SearchResponse, VariantsResponse
from location_mapper.llm.prompts import build_search_messages, build_variants_messages
from location_mapper.services.embedding import COUNTRY_CODE_METADATA_KEY, to_document

logger = logging.getLogger(__name__)

TOP_K = 5
MAX_VARIANTS = 5
# Above the number of cities that share the most common name (San Fernando, 18)
EXACT_MATCH_LIMIT = 20

FindCities = Callable[[Iterable[int]], dict[int, City]]
# Name, country code, limit
FindCitiesByName = Callable[[str, str | None, int], list[City]]


def build_query(location_name: str, country_iso2_code: str | None = None) -> str:
    query = f"Location '{location_name}'"
    if country_iso2_code:
        query += f" in country '{country_iso2_code}'"
    return query


def _without_clients(inputs: dict[str, Any]) -> dict[str, Any]:
    """The store and the lookup function are not inputs worth showing in a trace."""
    clients = ("store", "find_by_name")
    return {name: value for name, value in inputs.items() if name not in clients}


@traceable(run_type="retriever", process_inputs=_without_clients)
def find_candidates(
    store: VectorStore,
    find_by_name: FindCitiesByName,
    location_name: str,
    country_iso2_code: str | None = None,
) -> list[Document]:
    """Documents of the cities with exactly this name, then the closest ones in the vector store.

    Each city once: up to `EXACT_MATCH_LIMIT` by name and up to `TOP_K` by similarity, which has
    no threshold. A country code limits both searches to the country.
    """
    named = find_by_name(location_name, country_iso2_code, EXACT_MATCH_LIMIT)
    exact = [to_document(city) for city in named]
    exact_ids = {document.id for document in exact}
    similar = _similar_documents(store, location_name, country_iso2_code)
    return exact + [document for document in similar if document.id not in exact_ids]


def _similar_documents(
    store: VectorStore, location_name: str, country_iso2_code: str | None
) -> list[Document]:
    query = build_query(location_name, country_iso2_code)
    if not country_iso2_code:
        return store.similarity_search(query, k=TOP_K)
    # Codes in the metadata are upper case
    only_country = {COUNTRY_CODE_METADATA_KEY: country_iso2_code.upper()}
    return store.similarity_search(query, k=TOP_K, filter=only_country)


class MatchingService:
    """Candidate search → LLM choice → city data from PostgreSQL. Requests are independent."""

    def __init__(
        self,
        store: VectorStore,
        chat_model: BaseChatModel,
        find_cities: FindCities,
        find_by_name: FindCitiesByName,
    ):
        self._store = store
        self._chat_model = chat_model
        self._find_cities = find_cities
        self._find_by_name = find_by_name

    @traceable(name="match_location")
    def match(
        self,
        location_name: str,
        country_iso2_code: str | None = None,
        do_your_best: bool = False,
    ) -> list[MatchedCity]:
        matched = self._search(location_name, country_iso2_code)
        if do_your_best and not matched:
            matched = self._search_variants(location_name, country_iso2_code)
        return matched

    def _search(self, location_name: str, country_iso2_code: str | None) -> list[MatchedCity]:
        query = build_query(location_name, country_iso2_code)
        candidates = find_candidates(
            self._store, self._find_by_name, location_name, country_iso2_code
        )
        if not candidates:
            # Without context the LLM could only invent a cityId
            return []
        messages = build_search_messages(query, candidates)
        matches = ask(self._chat_model, messages, SearchResponse).matches
        return self._with_cities(_among_candidates(matches, candidates))

    def _with_cities(self, matches: list[CityMatch]) -> list[MatchedCity]:
        """Adds city data; each city once, sorted by descending confidence.

        Matches with an ID that is not in the database are dropped.
        """
        if not matches:
            return []
        cities = self._find_cities({match.city_id for match in matches})
        unknown = sorted({match.city_id for match in matches} - cities.keys())
        if unknown:
            logger.warning("LLM returned unknown city IDs: %s", unknown)
        return _best_per_city(
            [
                MatchedCity(cities[match.city_id], match.confidence)
                for match in matches
                if match.city_id in cities
            ]
        )

    def _search_variants(
        self, location_name: str, country_iso2_code: str | None
    ) -> list[MatchedCity]:
        """`doYourBest` fallback: the LLM suggests cities and each one is searched again."""
        query = build_query(location_name, country_iso2_code)
        variants = ask(self._chat_model, build_variants_messages(query), VariantsResponse).variants
        found = [
            item
            for variant in variants[:MAX_VARIANTS]
            # The requested country beats the LLM guess, otherwise the filter could be bypassed
            for item in self._search(variant.city, country_iso2_code or variant.country_iso2_code)
        ]
        return _best_per_city(found)


def _among_candidates(matches: list[CityMatch], candidates: list[Document]) -> list[CityMatch]:
    """Drops cities the LLM was not given, which also keeps the country filter."""
    candidate_ids = {int(document.id) for document in candidates if document.id}
    foreign = sorted({match.city_id for match in matches} - candidate_ids)
    if foreign:
        logger.warning("LLM returned city IDs that are not candidates: %s", foreign)
    return [match for match in matches if match.city_id in candidate_ids]


def _best_per_city(found: list[MatchedCity]) -> list[MatchedCity]:
    """Each city once, with its highest confidence; sorted by descending confidence."""
    best: dict[int, MatchedCity] = {}
    for item in sorted(found, key=lambda item: item.confidence, reverse=True):
        best.setdefault(item.city.id, item)
    return list(best.values())
