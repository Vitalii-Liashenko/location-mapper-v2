import json
import logging
from collections.abc import Callable, Iterator
from typing import Any

import httpx2 as httpx
import pytest
from fastapi.testclient import TestClient
from langchain_openai import ChatOpenAI
from test_matching_service import KYIV, NOTHING, VARIANTS, FakeLlm, make_service

from location_mapper.dependencies import get_matching_service
from location_mapper.llm.chains import response_format
from location_mapper.llm.models import SearchResponse, VariantsResponse
from location_mapper.main import app

URL = "/api/locations/match"
TRUNCATED = '{"matches": [{"cityId": 1, "confi'

Handler = Callable[[httpx.Request], httpx.Response]


@pytest.fixture(autouse=True)
def clear_overrides() -> Iterator[None]:
    yield
    app.dependency_overrides.clear()


def post(llm: Any, do_your_best: bool = False) -> httpx.Response:
    service = make_service(llm)
    app.dependency_overrides[get_matching_service] = lambda: service
    body = {"location": {"locationName": "Kyiv"}, "options": {"doYourBest": do_your_best}}
    return TestClient(app).post(URL, json=body)


def openai_model(handler: Handler) -> ChatOpenAI:
    """The real client with a fake network, without its own retries."""
    return ChatOpenAI(
        model="gpt-4o-mini",
        openai_api_key="test-key",
        max_retries=0,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )


def completion(content: str | None, finish_reason: str = "stop", **message: Any) -> httpx.Response:
    choice = {
        "index": 0,
        "finish_reason": finish_reason,
        "message": {"role": "assistant", "content": content, **message},
    }
    body = {"id": "1", "object": "chat.completion", "created": 0, "model": "gpt-4o-mini"}
    return httpx.Response(200, json={**body, "choices": [choice]})


def assert_error(response: httpx.Response, status: int, error: str) -> None:
    assert response.status_code == status
    body = response.json()
    assert set(body) == {"timestamp", "status", "error", "path"}
    assert (body["status"], body["error"], body["path"]) == (status, error, URL)


@pytest.mark.parametrize("bad", [TRUNCATED, "", '{"matches": [{"cityId": 1, "confidence": 7}]}'])
def test_invalid_answer_is_requested_again(bad: str) -> None:
    llm = FakeLlm(responses=[bad, KYIV])

    response = post(llm)

    assert response.status_code == 200
    assert [match["cityId"] for match in response.json()["matches"]] == [1]
    assert len(llm.prompts) == 2


def test_two_invalid_answers_give_502(caplog: pytest.LogCaptureFixture) -> None:
    llm = FakeLlm(responses=[TRUNCATED, TRUNCATED, KYIV])

    assert_error(post(llm), 502, "Bad Gateway")

    assert len(llm.prompts) == 2
    assert "Invalid LLM answer for SearchResponse, attempt 2 of 2: answer: json_invalid" in (
        caplog.text
    )


@pytest.mark.parametrize(
    "bad",
    ["not json", '{"variants": [{"city": "Kyiv", "countryIso2Code": "UA\',\'confidence\':0.9"}]}'],
    ids=["not json", "garbage in the country code"],
)
def test_invalid_variants_are_requested_again(bad: str) -> None:
    llm = FakeLlm(responses=[NOTHING, bad, VARIANTS, KYIV, NOTHING])

    response = post(llm, do_your_best=True)

    assert [match["cityId"] for match in response.json()["matches"]] == [1]
    assert len(llm.prompts) == 5


@pytest.mark.parametrize(
    "bad",
    [
        completion(TRUNCATED, "length"),
        completion("", "content_filter"),
        completion(None, refusal="I can't help with that"),
    ],
    ids=["truncated", "content filter", "refusal"],
)
def test_unusable_openai_answer_is_requested_again(bad: httpx.Response) -> None:
    answers = [bad, completion(KYIV)]

    response = post(openai_model(lambda request: answers.pop(0)))

    assert response.status_code == 200
    assert answers == []


def test_each_request_sends_its_own_schema() -> None:
    sent: list[Any] = []
    answers = [completion(NOTHING), completion(NOTHING)]

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content)["response_format"])
        return answers.pop(0)

    post(openai_model(handler), do_your_best=True)

    assert sent == [response_format(SearchResponse), response_format(VariantsResponse)]


@pytest.mark.parametrize("schema", [SearchResponse, VariantsResponse])
def test_schema_meets_strict_mode_requirements(
    schema: type[SearchResponse] | type[VariantsResponse],
) -> None:
    json_schema = response_format(schema)["json_schema"]
    root = json_schema["schema"]

    assert json_schema["strict"] is True
    for item in [root, *root["$defs"].values()]:
        assert item["additionalProperties"] is False
        assert set(item["required"]) == set(item["properties"])
        assert all("default" not in field for field in item["properties"].values())


def test_variant_schema_has_every_field_the_prompt_asks_for() -> None:
    variant = response_format(VariantsResponse)["json_schema"]["schema"]["$defs"]["LocationVariant"]

    assert set(variant["properties"]) == {"city", "countryIso2Code", "confidence"}


def raise_error(error: type[httpx.TransportError]) -> Handler:
    def handler(request: httpx.Request) -> httpx.Response:
        raise error("no network", request=request)

    return handler


@pytest.mark.parametrize(
    "handler",
    [
        raise_error(httpx.ConnectError),
        raise_error(httpx.ReadTimeout),
        lambda request: httpx.Response(429, json={"error": {"message": "org-secret"}}),
        lambda request: httpx.Response(500, json={"error": {"message": "org-secret"}}),
    ],
    ids=["connection", "timeout", "rate limit", "server error"],
)
def test_unavailable_openai_gives_503_without_retry(
    handler: Handler, caplog: pytest.LogCaptureFixture
) -> None:
    calls: list[httpx.Request] = []

    def counting(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return handler(request)

    with caplog.at_level(logging.WARNING):
        assert_error(post(openai_model(counting)), 503, "Service Unavailable")

    assert len(calls) == 1
    assert "OpenAI is unavailable" in caplog.text
    assert "org-secret" not in caplog.text
