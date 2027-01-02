"""Runs the requests from tests/evaluation/cases.json and measures the responses.

Run from the project root while the app is up: `uv run python scripts/evaluate.py`.
Cities are compared by `cityId`. A case passes when the status is the expected one and the matched
cities are exactly the expected ones. Recall and precision are reported for the matches, and
recall@k for the candidate search alone, which this script runs itself, so it needs the databases
and the same settings as the app. `--output` saves the results, for example as the baseline.
Exit code 1 if any case fails.
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from collections.abc import Iterable
from datetime import date
from pathlib import Path
from typing import Any

from langchain_core.vectorstores import VectorStore

from location_mapper.config import get_settings
from location_mapper.dependencies import find_cities_by_name, get_vector_store
from location_mapper.services.matching import (
    EXACT_MATCH_LIMIT,
    TOP_K,
    FindCitiesByName,
    find_candidates,
)

CASES = Path(__file__).parents[1] / "tests" / "evaluation" / "cases.json"

METRICS = ("recall", "precision", "recallAtK")


def problems(case: dict[str, Any], status: int, body: Any) -> list[str]:
    if status != case["expectedStatus"]:
        return [f"status: expected {case['expectedStatus']}, got {status}"]
    if status != 200:
        return []

    expected = _by_id(case["expectedCities"])
    found = _by_id(body["matches"])
    return [f"missing {expected[i]}" for i in sorted(expected.keys() - found.keys())] + [
        f"unexpected {found[i]}" for i in sorted(found.keys() - expected.keys())
    ]


def match_metrics(case: dict[str, Any], body: Any) -> dict[str, float | None]:
    """Recall and precision of the matches; a failed request (no body) matched nothing.

    A value is None when there is nothing to divide by: no expected or no matched cities.
    """
    expected = _by_id(case["expectedCities"]).keys()
    found = _by_id(body["matches"] if body else []).keys()
    return {"recall": _share(expected, found), "precision": _share(found, expected)}


def recall_at_k(case: dict[str, Any], candidate_ids: Iterable[int]) -> float | None:
    """Share of the expected cities that the candidate search returned."""
    return _share(_by_id(case["expectedCities"]).keys(), set(candidate_ids))


def candidate_ids(
    store: VectorStore, find_by_name: FindCitiesByName, request: dict[str, Any]
) -> list[int]:
    location = request["location"]
    candidates = find_candidates(
        store, find_by_name, location["locationName"], location.get("countryIso2Code")
    )
    return [int(document.id) for document in candidates if document.id]


def averages(results: list[dict[str, Any]]) -> dict[str, float | None]:
    """Mean of each metric over the cases that have it."""
    means: dict[str, float | None] = {}
    for name in METRICS:
        values = [result[name] for result in results if result[name] is not None]
        means[name] = round(sum(values) / len(values), 3) if values else None
    return means


def _share(cities: Iterable[int], others: Iterable[int]) -> float | None:
    """Which part of `cities` is also in `others`."""
    cities = set(cities)
    return len(cities & set(others)) / len(cities) if cities else None


def _by_id(cities: list[dict[str, Any]]) -> dict[int, str]:
    return {
        city["cityId"]: f"{city['cityName']} {city['countryIso2Code']} {city['cityId']}"
        for city in cities
    }


def _post(url: str, payload: Any) -> tuple[int, Any]:
    request = urllib.request.Request(
        url, json.dumps(payload).encode(), {"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, None


def _run_case(url: str, store: VectorStore, case: dict[str, Any]) -> dict[str, Any]:
    status, body = _post(url, case["request"])
    # Invalid requests and cases with no expected city have nothing to search for
    candidates = []
    if case["expectedCities"]:
        candidates = candidate_ids(store, find_cities_by_name, case["request"])
    return {
        "id": case["id"],
        "problems": problems(case, status, body),
        **match_metrics(case, body),
        "recallAtK": recall_at_k(case, candidates),
    }


def _format(metrics: dict[str, Any]) -> str:
    return " ".join(
        f"{name}={'-' if metrics[name] is None else format(metrics[name], '.2f')}"
        for name in METRICS
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8082")
    parser.add_argument("--output", type=Path, help="JSON file for the results")
    arguments = parser.parse_args()
    url = arguments.base_url + "/api/locations/match"

    cases = json.loads(CASES.read_text(encoding="utf-8"))
    settings = get_settings()
    store = get_vector_store()
    results = []
    for case in cases:
        result = _run_case(url, store, case)
        results.append(result)
        print(
            f"{'FAIL' if result['problems'] else 'ok':4} {case['id']}: {_format(result)}"
            + "".join(f"\n     {p}" for p in result["problems"])
        )

    passed = sum(not result["problems"] for result in results)
    mean = averages(results)
    print(f"Passed {passed} of {len(cases)}; mean {_format(mean)} (k={TOP_K})")
    if arguments.output:
        report = {
            "date": date.today().isoformat(),
            "chatModel": settings.chat_model,
            "chatTemperature": settings.chat_temperature,
            "embeddingModel": settings.embedding_model,
            "topK": TOP_K,
            "exactMatchLimit": EXACT_MATCH_LIMIT,
            "passed": passed,
            "total": len(cases),
            **mean,
            "cases": results,
        }
        text = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
        arguments.output.write_text(text, encoding="utf-8", newline="\n")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
