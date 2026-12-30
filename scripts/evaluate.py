"""Runs the requests from tests/evaluation/cases.json and checks the responses.

Run while the app is up: `uv run python scripts/evaluate.py`.
A case passes when the status is the expected one and every expected city is among the matches.
A case that expects no cities passes only when nothing is matched.
Exit code 1 if any case fails.
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

CASES = Path(__file__).parents[1] / "tests" / "evaluation" / "cases.json"


def problems(case: dict[str, Any], status: int, body: Any) -> list[str]:
    if status != case["expectedStatus"]:
        return [f"status: expected {case['expectedStatus']}, got {status}"]
    if status != 200:
        return []

    expected = {_city(city) for city in case["expectedCities"]}
    found = {_city(match) for match in body["matches"]}
    if not expected:
        return [f"expected no matches, got {', '.join(sorted(found))}"] if found else []
    return [f"missing {city}" for city in sorted(expected - found)]


def _city(item: dict[str, Any]) -> str:
    return f"{item['cityName']} {item['countryIso2Code']}"


def _post(url: str, payload: Any) -> tuple[int, Any]:
    request = urllib.request.Request(
        url, json.dumps(payload).encode(), {"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8082")
    url = parser.parse_args().base_url + "/api/locations/match"

    cases = json.loads(CASES.read_text(encoding="utf-8"))
    failed = 0
    for case in cases:
        found = problems(case, *_post(url, case["request"]))
        failed += bool(found)
        print(f"{'FAIL' if found else 'ok':4} {case['id']}" + "".join(f"\n     {p}" for p in found))

    print(f"Passed {len(cases) - failed} of {len(cases)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
