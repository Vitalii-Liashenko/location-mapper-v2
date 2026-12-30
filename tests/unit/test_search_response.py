import pytest
from pydantic import ValidationError

from location_mapper.llm.models import CityMatch, SearchResponse


def test_parses_matches_and_ignores_extra_fields() -> None:
    content = '{"matches": [{"cityId": 1804382913, "confidence": 0.95, "note": "x"}]}'

    response = SearchResponse.model_validate_json(content)

    assert response.matches == [CityMatch(cityId=1804382913, confidence=0.95)]


@pytest.mark.parametrize("content", ["{}", '{"matches": []}', '{"matches": null}'])
def test_unknown_location_gives_no_matches(content: str) -> None:
    assert SearchResponse.model_validate_json(content).matches == []


@pytest.mark.parametrize(
    "content",
    [
        "",
        "not json",
        '```json\n{"matches": []}\n```',
        "[]",
        '{"matches": [{"confidence": 0.5}]}',
        '{"matches": [{"cityId": 1}]}',
        '{"matches": [{"cityId": "Kyiv", "confidence": 0.5}]}',
        '{"matches": [{"cityId": 1, "confidence": 1.5}]}',
    ],
)
def test_bad_response_is_rejected(content: str) -> None:
    with pytest.raises(ValidationError):
        SearchResponse.model_validate_json(content)
