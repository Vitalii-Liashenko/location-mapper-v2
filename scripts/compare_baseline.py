"""Проганяє запити з tests/evaluation/cases.json і порівнює відповіді з еталоном Java.

Запуск при піднятому застосунку: `uv run python scripts/compare_baseline.py`.
Порівнюються статус, набір cityId та confidence з допуском. Тіла помилок не порівнюються.
Код виходу 1, якщо є розбіжність без пояснення в explanations.json.
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

EVALUATION = Path(__file__).parents[1] / "tests" / "evaluation"
# Між прогонами однієї Java-версії confidence коливався на ±0.05
CONFIDENCE_TOLERANCE = 0.05


def differences(
    java_status: int, java_body: Any, python_status: int, python_body: Any
) -> list[str]:
    if java_status != python_status:
        return [f"статус: Java {java_status}, Python {python_status}"]
    if java_status != 200:
        return []

    java, python = _confidences(java_body), _confidences(python_body)
    if java.keys() != python.keys():
        return [f"cityId: Java {sorted(java)}, Python {sorted(python)}"]
    return [
        f"confidence для {city_id}: Java {java[city_id]}, Python {python[city_id]}"
        for city_id in sorted(java)
        # 1e-9, щоб різниця рівно в допуск не стала розбіжністю через float
        if abs(java[city_id] - python[city_id]) > CONFIDENCE_TOLERANCE + 1e-9
    ]


def _confidences(body: Any) -> dict[int, float]:
    return {match["cityId"]: match["confidence"] for match in body["matches"]}


def _cities(status: int, body: Any) -> str:
    if status != 200:
        return str(status)
    found = [f"{m['cityName']} {m['countryIso2Code']} ({m['confidence']})" for m in body["matches"]]
    return ", ".join(found) or "порожньо"


def _post(url: str, payload: Any) -> tuple[int, Any]:
    request = urllib.request.Request(
        url, json.dumps(payload).encode(), {"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, None


def _load(name: str) -> Any:
    return json.loads((EVALUATION / name).read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8082")
    url = parser.parse_args().base_url + "/api/locations/match"

    baseline = {item["id"]: item for item in _load("baseline.json")}
    explanations: dict[str, str] = _load("explanations.json")
    rows, notes, unexplained = [], [], 0

    cases = _load("cases.json")
    for case in cases:
        case_id = case["id"]
        java = baseline[case_id]
        status, body = _post(url, case["request"])
        found = differences(java["status"], java["body"], status, body)
        rows.append(
            f"| `{case_id}` | {_cities(java['status'], java['body'])} "
            f"| {_cities(status, body)} | {'❌' if found else '✅'} |"
        )
        if found:
            explanation = explanations.get(case_id)
            unexplained += explanation is None
            notes.append(
                f"- `{case_id}`: {'; '.join(found)}. {explanation or '**Без пояснення.**'}"
            )

    report = "\n".join(
        [
            "# Порівняння Python з еталоном Java",
            "",
            f"Збіглося {len(cases) - len(notes)} з {len(cases)} запитів; "
            f"розбіжностей без пояснення: {unexplained}.",
            f"Допуск для `confidence`: {CONFIDENCE_TOLERANCE}.",
            "",
            "| Запит | Java | Python | |",
            "|---|---|---|---|",
            *rows,
            "",
            "## Розбіжності",
            "",
            *(notes or ["Немає."]),
            "",
        ]
    )
    (EVALUATION / "report.md").write_text(report, encoding="utf-8")
    print(report)
    return 1 if unexplained else 0


if __name__ == "__main__":
    sys.exit(main())
