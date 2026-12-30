from unittest.mock import MagicMock

from langsmith import Client, tracing_context
from test_matching_service import KYIV, NOTHING, VARIANTS, FakeLlm, make_service


def test_fallback_request_is_one_trace_with_searches_and_model_calls() -> None:
    client = MagicMock(spec=Client)
    service = make_service(FakeLlm(responses=[NOTHING, VARIANTS, KYIV, KYIV]))

    with tracing_context(enabled=True, client=client):
        service.match("Mother of cities", do_your_best=True)

    runs = [call.kwargs for call in client.create_run.call_args_list]
    root = runs[0]
    assert root["name"] == "match_location"
    assert [run["run_type"] for run in runs[1:]] == ["retriever", "llm", "llm"] + [
        "retriever",
        "llm",
    ] * 2
    assert {run["trace_id"] for run in runs} == {root["id"]}
    retriever = runs[1]
    assert retriever["inputs"] == {"location_name": "Mother of cities", "country_iso2_code": None}
