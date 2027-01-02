import json
from collections.abc import Iterable
from typing import Any

import pytest
from fakes import FakeStore
from fastapi.testclient import TestClient
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import BaseMessage

from location_mapper.dependencies import get_matching_service
from location_mapper.domain.models import City
from location_mapper.main import app
from location_mapper.services.matching import MAX_VARIANTS, FindCities, MatchingService

CITIES = {
    1: City(1, "Київ", "Kyiv", "UA", "50.4500", "30.5233"),
    2: City(2, "São Paulo", "Sao Paulo", "BR", "-23.5504", "-46.6339"),
}
NOTHING = "{}"
KYIV = '{"matches": [{"cityId": 1, "confidence": 0.9}]}'
SAO_PAULO = '{"matches": [{"cityId": 2, "confidence": 0.8}]}'
VARIANTS = (
    '{"variants": [{"city": "Kyiv", "countryIso2Code": "UA", "confidence": 0.9},'
    ' {"city": "Sao Paulo", "countryIso2Code": "BR", "confidence": 0.5}]}'
)


class FakeLlm(FakeListChatModel):
    """Returns the answers in turn and remembers what it was asked."""

    prompts: list[str] = []

    def _call(self, messages: list[BaseMessage], *args: Any, **kwargs: Any) -> str:
        self.prompts.append(messages[-1].text)
        return super()._call(messages, *args, **kwargs)


def find_cities(ids: Iterable[int]) -> dict[int, City]:
    return {city_id: CITIES[city_id] for city_id in ids if city_id in CITIES}


def find_by_name(name: str, country_iso2_code: str | None, limit: int) -> list[City]:
    found = [
        city
        for city in CITIES.values()
        if name.lower() in (city.name.lower(), city.name_ascii.lower())
        and country_iso2_code in (None, city.country_iso2_code)
    ]
    return found[:limit]


def make_service(llm: FakeLlm, cities: FindCities = find_cities) -> MatchingService:
    store = FakeStore(DeterministicFakeEmbedding(size=8))
    store.add_texts(
        ["id=1, name=Kyiv", "id=2, name=Sao Paulo"],
        metadatas=[{"countryIso2Code": "UA"}, {"countryIso2Code": "BR"}],
        ids=["1", "2"],
    )
    return MatchingService(store, llm, cities, find_by_name)


def test_matches_are_sorted_by_confidence_and_get_city_data() -> None:
    llm = FakeLlm(
        responses=[
            '{"matches": [{"cityId": 1, "confidence": 0.7}, {"cityId": 2, "confidence": 0.8}]}'
        ]
    )

    matched = make_service(llm).match("Kyiv")

    assert [(item.city, item.confidence) for item in matched] == [
        (CITIES[2], 0.8),
        (CITIES[1], 0.7),
    ]
    assert llm.prompts[0].endswith("Question: Location 'Kyiv'\n")


def test_unknown_city_id_from_llm_is_skipped() -> None:
    llm = FakeLlm(
        responses=[
            '{"matches": [{"cityId": 99, "confidence": 0.9}, {"cityId": 1, "confidence": 0.8}]}'
        ]
    )

    matched = make_service(llm).match("Kyiv")

    assert [item.city.id for item in matched] == [1]


def test_only_unknown_ids_count_as_nothing_found() -> None:
    unknown = '{"matches": [{"cityId": 99, "confidence": 0.9}]}'
    llm = FakeLlm(responses=[unknown, VARIANTS, KYIV, unknown])

    matched = make_service(llm).match("Kyiv", do_your_best=True)

    assert [item.city.id for item in matched] == [1]


def test_candidate_missing_from_the_database_is_skipped() -> None:
    llm = FakeLlm(responses=[KYIV])

    assert make_service(llm, lambda ids: {}).match("Kyiv") == []


def test_city_outside_the_country_filter_is_dropped(caplog: pytest.LogCaptureFixture) -> None:
    llm = FakeLlm(
        responses=[
            '{"matches": [{"cityId": 2, "confidence": 0.9}, {"cityId": 1, "confidence": 0.8}]}'
        ]
    )

    matched = make_service(llm).match("Kyiv", "UA")

    assert [item.city.id for item in matched] == [1]
    assert "not candidates: [2]" in caplog.text


def test_duplicated_id_is_returned_once_with_the_highest_confidence() -> None:
    llm = FakeLlm(
        responses=[
            '{"matches": [{"cityId": 1, "confidence": 0.4}, {"cityId": 1, "confidence": 0.9}]}'
        ]
    )

    matched = make_service(llm).match("Kyiv")

    assert [(item.city.id, item.confidence) for item in matched] == [(1, 0.9)]


def test_only_max_variants_are_searched() -> None:
    variants = json.dumps({"variants": [{"city": f"City {number}"} for number in range(10)]})
    llm = FakeLlm(responses=[NOTHING, variants, *[NOTHING] * 10])

    make_service(llm).match("Mother of cities", do_your_best=True)

    searched = llm.prompts[2:]
    assert len(searched) == MAX_VARIANTS == 5
    assert searched[-1].endswith("Question: Location 'City 4'\n")


@pytest.mark.parametrize(("answer", "do_your_best"), [(KYIV, True), (NOTHING, False)])
def test_fallback_is_not_called(answer: str, do_your_best: bool) -> None:
    llm = FakeLlm(responses=[answer, VARIANTS])

    make_service(llm).match("Kyiv", do_your_best=do_your_best)

    assert len(llm.prompts) == 1


def test_every_variant_is_searched() -> None:
    llm = FakeLlm(responses=[NOTHING, VARIANTS, KYIV, SAO_PAULO])

    matched = make_service(llm).match("Mother of cities", do_your_best=True)

    assert [item.city.id for item in matched] == [1, 2]
    assert llm.prompts[1] == "Location 'Mother of cities'"
    assert llm.prompts[2].endswith("Question: Location 'Kyiv' in country 'UA'\n")
    assert llm.prompts[3].endswith("Question: Location 'Sao Paulo' in country 'BR'\n")


@pytest.mark.parametrize("variants", [NOTHING, '{"variants": []}', '{"variants": null}'])
def test_no_variants_gives_empty_result(variants: str) -> None:
    llm = FakeLlm(responses=[NOTHING, variants])

    assert make_service(llm).match("Atlantis", do_your_best=True) == []


def test_endpoint_returns_city_data_with_ascii_name() -> None:
    service = make_service(FakeLlm(responses=[SAO_PAULO]))
    app.dependency_overrides[get_matching_service] = lambda: service
    try:
        response = TestClient(app).post(
            "/api/locations/match", json={"location": {"locationName": "Sampa"}}
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {
        "matches": [
            {
                "countryIso2Code": "BR",
                "cityName": "Sao Paulo",
                "cityId": 2,
                "latitude": "-23.5504",
                "longitude": "-46.6339",
                "confidence": 0.8,
                "adminName": None,
                "population": None,
            }
        ]
    }


def test_llm_is_not_asked_when_country_has_no_cities() -> None:
    llm = FakeLlm(responses=[KYIV])

    assert make_service(llm).match("Kyiv", "FR") == []
    assert llm.prompts == []


def test_variants_are_searched_only_in_requested_country() -> None:
    llm = FakeLlm(responses=[NOTHING, VARIANTS, KYIV, KYIV])

    make_service(llm).match("Mother of cities", "UA", do_your_best=True)

    # The second variant suggests BR, but the search stays in UA
    assert "id=2" not in llm.prompts[3]
    assert llm.prompts[3].endswith("Question: Location 'Sao Paulo' in country 'UA'\n")


def test_variant_results_are_deduplicated_and_sorted_by_confidence() -> None:
    first = '{"matches": [{"cityId": 2, "confidence": 0.4}, {"cityId": 1, "confidence": 0.6}]}'
    second = '{"matches": [{"cityId": 2, "confidence": 0.95}]}'
    # Without a country in the variants both searches see both cities
    variants = '{"variants": [{"city": "Kyiv"}, {"city": "Sao Paulo"}]}'
    llm = FakeLlm(responses=[NOTHING, variants, first, second])

    matched = make_service(llm).match("Mother of cities", do_your_best=True)

    assert [(item.city.id, item.confidence) for item in matched] == [(2, 0.95), (1, 0.6)]
