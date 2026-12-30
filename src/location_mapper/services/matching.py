from collections.abc import Callable, Iterable

from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.vectorstores import VectorStore

from location_mapper.domain.models import City, MatchedCity
from location_mapper.llm.models import CityMatch, SearchResponse, VariantsResponse
from location_mapper.llm.prompts import build_search_messages, build_variants_messages
from location_mapper.services.embedding import COUNTRY_CODE_METADATA_KEY

TOP_K = 3

FindCities = Callable[[Iterable[int]], dict[int, City]]


def build_query(location_name: str, country_iso2_code: str | None = None) -> str:
    query = f"Location '{location_name}'"
    if country_iso2_code:
        query += f" in country '{country_iso2_code}'"
    return query


def find_candidates(
    store: VectorStore, location_name: str, country_iso2_code: str | None = None
) -> list[Document]:
    """Top-3 документи міст без порога схожості; з кодом країни лише серед її міст."""
    query = build_query(location_name, country_iso2_code)
    if not country_iso2_code:
        return store.similarity_search(query, k=TOP_K)
    # У metadata коди у верхньому регістрі
    only_country = {COUNTRY_CODE_METADATA_KEY: country_iso2_code.upper()}
    return store.similarity_search(query, k=TOP_K, filter=only_country)


class MatchingService:
    """Пошук кандидатів → вибір LLM → дані міст із PostgreSQL. Запити незалежні один від одного."""

    def __init__(self, store: VectorStore, chat_model: BaseChatModel, find_cities: FindCities):
        self._store = store
        self._chat_model = chat_model
        self._find_cities = find_cities

    def match(
        self,
        location_name: str,
        country_iso2_code: str | None = None,
        do_your_best: bool = False,
    ) -> list[MatchedCity]:
        matches = self._search(location_name, country_iso2_code)
        if do_your_best and not matches:
            matches = self._search_variants(location_name, country_iso2_code)
        if not matches:
            return []

        cities = self._find_cities({match.city_id for match in matches})
        # Невідомий ID від LLM дає KeyError і 500, як у Java (виправляється в кроці 8.2)
        return [MatchedCity(cities[match.city_id], match.confidence) for match in matches]

    def _search(self, location_name: str, country_iso2_code: str | None) -> list[CityMatch]:
        query = build_query(location_name, country_iso2_code)
        candidates = find_candidates(self._store, location_name, country_iso2_code)
        if not candidates:
            # Без контексту LLM могла б лише вигадати cityId
            return []
        answer = self._chat_model.invoke(build_search_messages(query, candidates))
        return SearchResponse.model_validate_json(answer.text).matches

    def _search_variants(
        self, location_name: str, country_iso2_code: str | None
    ) -> list[CityMatch]:
        """Fallback `doYourBest`: LLM пропонує міста, кожне з них знову проходить пошук."""
        query = build_query(location_name, country_iso2_code)
        answer = self._chat_model.invoke(build_variants_messages(query))
        variants = VariantsResponse.model_validate_json(answer.text).variants
        return [
            match
            for variant in variants
            # Країна із запиту важливіша за припущення LLM, інакше фільтр можна обійти
            for match in self._search(variant.city, country_iso2_code or variant.country_iso2_code)
        ]
