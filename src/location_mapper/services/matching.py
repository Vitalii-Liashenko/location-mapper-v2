import logging
from collections.abc import Callable, Iterable
from typing import Any

from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.vectorstores import VectorStore
from langsmith import traceable

from location_mapper.domain.models import City, MatchedCity
from location_mapper.llm.models import CityMatch, SearchResponse, VariantsResponse
from location_mapper.llm.prompts import build_search_messages, build_variants_messages
from location_mapper.services.embedding import COUNTRY_CODE_METADATA_KEY

logger = logging.getLogger(__name__)

TOP_K = 5

FindCities = Callable[[Iterable[int]], dict[int, City]]


def build_query(location_name: str, country_iso2_code: str | None = None) -> str:
    query = f"Location '{location_name}'"
    if country_iso2_code:
        query += f" in country '{country_iso2_code}'"
    return query


def _without_store(inputs: dict[str, Any]) -> dict[str, Any]:
    """The store is a client object, not an input worth showing in a trace."""
    return {name: value for name, value in inputs.items() if name != "store"}


@traceable(run_type="retriever", process_inputs=_without_store)
def find_candidates(
    store: VectorStore, location_name: str, country_iso2_code: str | None = None
) -> list[Document]:
    """Top `TOP_K` city documents with no similarity threshold; a country code limits them to it."""
    query = build_query(location_name, country_iso2_code)
    if not country_iso2_code:
        return store.similarity_search(query, k=TOP_K)
    # Codes in the metadata are upper case
    only_country = {COUNTRY_CODE_METADATA_KEY: country_iso2_code.upper()}
    return store.similarity_search(query, k=TOP_K, filter=only_country)


class MatchingService:
    """Candidate search → LLM choice → city data from PostgreSQL. Requests are independent."""

    def __init__(self, store: VectorStore, chat_model: BaseChatModel, find_cities: FindCities):
        self._store = store
        self._chat_model = chat_model
        self._find_cities = find_cities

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
        candidates = find_candidates(self._store, location_name, country_iso2_code)
        if not candidates:
            # Without context the LLM could only invent a cityId
            return []
        answer = self._chat_model.invoke(build_search_messages(query, candidates))
        return self._with_cities(SearchResponse.model_validate_json(answer.text).matches)

    def _with_cities(self, matches: list[CityMatch]) -> list[MatchedCity]:
        """Adds city data and sorts by descending confidence.

        Matches with an ID that is not in the database are dropped.
        """
        if not matches:
            return []
        cities = self._find_cities({match.city_id for match in matches})
        unknown = sorted({match.city_id for match in matches} - cities.keys())
        if unknown:
            logger.warning("LLM returned unknown city IDs: %s", unknown)
        return [
            MatchedCity(cities[match.city_id], match.confidence)
            for match in sorted(matches, key=lambda match: match.confidence, reverse=True)
            if match.city_id in cities
        ]

    def _search_variants(
        self, location_name: str, country_iso2_code: str | None
    ) -> list[MatchedCity]:
        """`doYourBest` fallback: the LLM suggests cities and each one is searched again."""
        query = build_query(location_name, country_iso2_code)
        answer = self._chat_model.invoke(build_variants_messages(query))
        variants = VariantsResponse.model_validate_json(answer.text).variants
        found = [
            item
            for variant in variants
            # The requested country beats the LLM guess, otherwise the filter could be bypassed
            for item in self._search(variant.city, country_iso2_code or variant.country_iso2_code)
        ]
        return _best_per_city(found)


def _best_per_city(found: list[MatchedCity]) -> list[MatchedCity]:
    """Each city once, with its highest confidence; sorted by descending confidence."""
    best: dict[int, MatchedCity] = {}
    for item in sorted(found, key=lambda item: item.confidence, reverse=True):
        best.setdefault(item.city.id, item)
    return list(best.values())
