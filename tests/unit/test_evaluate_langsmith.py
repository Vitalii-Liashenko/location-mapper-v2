from unittest.mock import MagicMock
from uuid import uuid4

from evaluate_langsmith import (
    passed,
    precision,
    recall,
    recall_of_candidates,
    sync_dataset,
    to_example,
)
from langsmith import Client


def case(case_id: str) -> dict[str, object]:
    return {
        "id": case_id,
        "category": "simple",
        "expectedStatus": 200,
        "expectedCities": [{"cityId": 1, "cityName": "Kyiv", "countryIso2Code": "UA"}],
        "request": {"location": {"locationName": case_id}},
    }


def test_dataset_is_made_equal_to_the_cases() -> None:
    client = MagicMock(spec=Client)
    removed_id = uuid4()
    client.list_examples.return_value = [
        MagicMock(id=to_example(case("kept"))["id"]),
        MagicMock(id=removed_id),
    ]

    sync_dataset(client, [case("kept"), case("added")])

    assert client.create_examples.call_args.kwargs["examples"] == [to_example(case("added"))]
    assert client.update_examples.call_args.kwargs["updates"] == [to_example(case("kept"))]
    client.delete_examples.assert_called_once_with([removed_id])


def test_evaluator_explains_a_failed_case() -> None:
    expected = to_example(case("kyiv"))["outputs"]

    result = passed({"status": 200, "body": {"matches": []}}, expected)

    assert result == {"key": "passed", "score": False, "comment": "missing Kyiv UA 1"}


def test_evaluators_report_the_metrics() -> None:
    expected = to_example(case("kyiv"))["outputs"]
    found = {"matches": [{"cityId": 2, "cityName": "Lviv", "countryIso2Code": "UA"}]}
    outputs = {"status": 200, "body": found, "candidateIds": [1, 2]}

    assert recall(outputs, expected) == {"key": "recall", "score": 0.0}
    assert precision(outputs, expected) == {"key": "precision", "score": 0.0}
    assert recall_of_candidates(outputs, expected) == {"key": "recallAtK", "score": 1.0}
