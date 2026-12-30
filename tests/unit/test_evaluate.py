from typing import Any

import pytest
from evaluate import problems


def case(status: int = 200, *cities: str) -> dict[str, Any]:
    return {"expectedStatus": status, "expectedCities": [city(name) for name in cities]}


def city(name: str) -> dict[str, str]:
    return {"cityName": name, "countryIso2Code": "UA"}


def body(*names: str) -> dict[str, Any]:
    return {"matches": [city(name) for name in names]}


@pytest.mark.parametrize(
    ("expected", "status", "response"),
    [
        (case(200, "Kyiv"), 200, body("Kyiv")),
        (case(200, "Kyiv"), 200, body("Lviv", "Kyiv")),
        (case(200), 200, body()),
        (case(400), 400, None),
    ],
)
def test_passing_responses(expected: dict[str, Any], status: int, response: Any) -> None:
    assert problems(expected, status, response) == []


@pytest.mark.parametrize(
    ("expected", "status", "response"),
    [
        (case(400), 500, None),
        (case(200, "Kyiv"), 200, body()),
        (case(200, "Kyiv"), 200, body("Lviv")),
        (case(200), 200, body("Kyiv")),
    ],
)
def test_failing_responses(expected: dict[str, Any], status: int, response: Any) -> None:
    assert len(problems(expected, status, response)) == 1
