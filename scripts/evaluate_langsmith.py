"""Runs tests/evaluation/cases.json as a LangSmith experiment.

Run from the project root: `uv run --env-file .env python scripts/evaluate_langsmith.py`.
The application runs inside this process, so it needs the databases and loaded data only.
The cases are copied to a LangSmith dataset first; passing and metrics are as in `evaluate.py`.
"""

import json
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from evaluate import CASES, candidate_ids, match_metrics, problems, recall_at_k
from fastapi.testclient import TestClient
from langsmith import Client

from location_mapper.config import get_settings
from location_mapper.dependencies import find_cities_by_name, get_vector_store
from location_mapper.main import app
from location_mapper.services.matching import EXACT_MATCH_LIMIT, TOP_K

DATASET = "location-mapper-cases"


def to_example(case: dict[str, Any]) -> dict[str, Any]:
    return {
        # A stable ID, so that a repeated run updates the example instead of adding a copy
        "id": uuid5(NAMESPACE_URL, f"{DATASET}/{case['id']}"),
        "inputs": case["request"],
        "outputs": {key: case[key] for key in ("expectedStatus", "expectedCities")},
        "metadata": {"case": case["id"], "category": case["category"]},
    }


def sync_dataset(client: Client, cases: list[dict[str, Any]]) -> None:
    """Makes the dataset equal to the cases file."""
    if client.has_dataset(dataset_name=DATASET):
        dataset = client.read_dataset(dataset_name=DATASET)
    else:
        dataset = client.create_dataset(DATASET, description="Location matching requests")

    existing = {example.id for example in client.list_examples(dataset_id=dataset.id)}
    examples = [to_example(case) for case in cases]
    new = [example for example in examples if example["id"] not in existing]
    changed = [example for example in examples if example["id"] in existing]
    removed = list(existing - {example["id"] for example in examples})

    if new:
        client.create_examples(dataset_id=dataset.id, examples=new)
    if changed:
        client.update_examples(dataset_id=dataset.id, updates=changed)
    if removed:
        client.delete_examples(removed)


def passed(outputs: dict[str, Any], reference_outputs: dict[str, Any]) -> dict[str, Any]:
    found = problems(reference_outputs, outputs["status"], outputs["body"])
    return {"key": "passed", "score": not found, "comment": "; ".join(found)}


def recall(outputs: dict[str, Any], reference_outputs: dict[str, Any]) -> dict[str, Any]:
    score = match_metrics(reference_outputs, outputs["body"])["recall"]
    return {"key": "recall", "score": score}


def precision(outputs: dict[str, Any], reference_outputs: dict[str, Any]) -> dict[str, Any]:
    score = match_metrics(reference_outputs, outputs["body"])["precision"]
    return {"key": "precision", "score": score}


def recall_of_candidates(
    outputs: dict[str, Any], reference_outputs: dict[str, Any]
) -> dict[str, Any]:
    return {"key": "recallAtK", "score": recall_at_k(reference_outputs, outputs["candidateIds"])}


def main() -> None:
    settings = get_settings()
    client = Client()
    sync_dataset(client, json.loads(CASES.read_text(encoding="utf-8")))

    # A server error becomes a failed case with status 500, not a crash of the run
    app_client = TestClient(app, raise_server_exceptions=False)

    def match(inputs: dict[str, Any]) -> dict[str, Any]:
        response = app_client.post("/api/locations/match", json=inputs)
        body = response.json() if response.status_code == 200 else None
        # An invalid request has no location to search for
        valid = response.status_code != 400
        candidates = []
        if valid:
            candidates = candidate_ids(get_vector_store(), find_cities_by_name, inputs)
        return {"status": response.status_code, "body": body, "candidateIds": candidates}

    client.evaluate(
        match,
        data=DATASET,
        evaluators=[passed, recall, precision, recall_of_candidates],
        experiment_prefix=settings.chat_model,
        # Shown next to the experiment, to tell the runs apart when comparing them
        metadata={
            "chat_model": settings.chat_model,
            "chat_temperature": settings.chat_temperature,
            "embedding_model": settings.embedding_model,
            "top_k": TOP_K,
            "exact_match_limit": EXACT_MATCH_LIMIT,
        },
        max_concurrency=4,
    )
    client.flush()


if __name__ == "__main__":
    main()
