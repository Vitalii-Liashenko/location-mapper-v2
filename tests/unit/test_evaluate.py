import csv
import json
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from evaluate import CASES, averages, candidate_ids, match_metrics, problems, recall_at_k
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore

from location_mapper.services.matching import EXACT_MATCH_LIMIT

IDS = {"Kyiv": 1, "Lviv": 2, "Odesa": 3}
CITIES_CSV = Path(__file__).parents[2] / "data" / "worldcities.csv"


def case(status: int = 200, *cities: str) -> dict[str, Any]:
    return {"expectedStatus": status, "expectedCities": [city(name) for name in cities]}


def city(name: str) -> dict[str, Any]:
    return {"cityId": IDS[name], "cityName": name, "countryIso2Code": "UA"}


def body(*names: str) -> dict[str, Any]:
    return {"matches": [city(name) for name in names]}


@pytest.mark.parametrize(
    ("expected", "status", "response"),
    [
        (case(200, "Kyiv"), 200, body("Kyiv")),
        (case(200, "Kyiv", "Lviv"), 200, body("Lviv", "Kyiv")),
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
        (case(200, "Kyiv"), 200, body("Kyiv", "Lviv")),
        (case(200), 200, body("Kyiv")),
    ],
)
def test_failing_responses(expected: dict[str, Any], status: int, response: Any) -> None:
    assert len(problems(expected, status, response)) == 1


def test_cities_are_compared_by_id_not_by_name() -> None:
    namesake = {"matches": [city("Kyiv") | {"cityId": 99}]}

    assert problems(case(200, "Kyiv"), 200, namesake) == [
        "missing Kyiv UA 1",
        "unexpected Kyiv UA 99",
    ]


@pytest.mark.parametrize(
    ("expected", "response", "recall", "precision"),
    [
        (case(200, "Kyiv"), body("Kyiv"), 1.0, 1.0),
        (case(200, "Kyiv"), body("Kyiv", "Lviv"), 1.0, 0.5),
        (case(200, "Kyiv", "Lviv"), body("Kyiv"), 0.5, 1.0),
        (case(200, "Kyiv"), body(), 0.0, None),
        (case(200, "Kyiv"), None, 0.0, None),
        (case(200), body("Kyiv"), None, 0.0),
        (case(200), body(), None, None),
    ],
)
def test_match_metrics(
    expected: dict[str, Any], response: Any, recall: float | None, precision: float | None
) -> None:
    assert match_metrics(expected, response) == {"recall": recall, "precision": precision}


def test_recall_at_k_counts_expected_cities_among_the_candidates() -> None:
    assert recall_at_k(case(200, "Kyiv", "Lviv"), [3, 2]) == 0.5
    assert recall_at_k(case(200), [3]) is None


def test_candidate_search_uses_the_requested_country() -> None:
    store = MagicMock(spec=VectorStore)
    store.similarity_search.return_value = [Document(id=str(i), page_content="") for i in (1, 2)]
    request = {"location": {"locationName": "Kyiv", "countryIso2Code": "ua"}}

    find_by_name = MagicMock(return_value=[])

    assert candidate_ids(store, find_by_name, request) == [1, 2]
    assert find_by_name.call_args.args == ("Kyiv", "ua", EXACT_MATCH_LIMIT)
    assert store.similarity_search.call_args.kwargs["filter"] == {"countryIso2Code": "UA"}


def test_averages_skip_cases_without_the_metric() -> None:
    results = [
        {"recall": 1.0, "precision": None, "recallAtK": None},
        {"recall": 0.5, "precision": 0.5, "recallAtK": None},
    ]

    assert averages(results) == {"recall": 0.75, "precision": 0.5, "recallAtK": None}


def test_expected_cities_are_in_the_csv() -> None:
    with CITIES_CSV.open(encoding="utf-8", newline="") as file:
        cities = {int(row["id"]): (row["city_ascii"], row["iso2"]) for row in csv.DictReader(file)}
    cases = json.loads(CASES.read_text(encoding="utf-8"))

    for item in cases:
        for expected in item["expectedCities"]:
            named = (expected["cityName"], expected["countryIso2Code"])
            assert cities.get(expected["cityId"]) == named, item["id"]
