from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from location_mapper.api.schemas import LocationMatchRequest
from location_mapper.dependencies import get_matching_service
from location_mapper.domain.models import City, MatchedCity
from location_mapper.main import app

client = TestClient(app)
URL = "/api/locations/match"


class StubService:
    def match(self, *args: object) -> list[MatchedCity]:
        city = City(1, "Kyiv", "Kyiv", "UA", "50.45", "30.5233", "Kyiv City", 2952301)
        return [MatchedCity(city, 0.99)]


@pytest.fixture(autouse=True)
def stub_service() -> Iterator[None]:
    app.dependency_overrides[get_matching_service] = StubService
    yield
    app.dependency_overrides.clear()


def test_valid_request_returns_camel_case() -> None:
    response = client.post(URL, json={"location": {"locationName": "Kyiv"}})

    assert response.status_code == 200
    match = response.json()["matches"][0]
    assert (match["adminName"], match["population"]) == ("Kyiv City", 2952301)
    assert set(match) == {
        "countryIso2Code",
        "cityName",
        "cityId",
        "latitude",
        "longitude",
        "confidence",
        "adminName",
        "population",
    }


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"location": {}},
        {"location": {"locationName": ""}},
        {"location": {"locationName": "   "}},
        {"location": {"locationName": "a" * 501}},
        {"location": {"locationName": "Kyiv", "countryIso2Code": "U"}},
        {"location": {"locationName": "Kyiv", "countryIso2Code": "UKR"}},
    ],
)
def test_invalid_request_returns_400(body: dict[str, Any]) -> None:
    response = client.post(URL, json=body)

    assert response.status_code == 400
    assert response.json()["error"] == "Bad Request"


def test_name_of_500_characters_is_allowed() -> None:
    response = client.post(URL, json={"location": {"locationName": "a" * 500}})

    assert response.status_code == 200


@pytest.mark.parametrize("extra", [{}, {"options": {}}])
def test_do_your_best_is_false_by_default(extra: dict[str, Any]) -> None:
    request = LocationMatchRequest.model_validate({"location": {"locationName": "Kyiv"}, **extra})

    assert request.options.do_your_best is False
