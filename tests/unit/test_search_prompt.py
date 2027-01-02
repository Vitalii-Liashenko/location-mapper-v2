import json

import pytest
from langchain_core.documents import Document
from pydantic import BaseModel

from location_mapper.llm.models import SearchResponse, VariantsResponse
from location_mapper.llm.prompts import SEARCH_PROMPT, VARIANTS_PROMPT, build_search_messages


@pytest.mark.parametrize(
    ("prompt", "schema"), [(SEARCH_PROMPT, SearchResponse), (VARIANTS_PROMPT, VariantsResponse)]
)
def test_example_in_prompt_is_a_valid_answer(prompt: str, schema: type[BaseModel]) -> None:
    example = prompt.split("Example of response:")[1].lstrip()
    # The search prompt goes on after the example
    parsed, _ = json.JSONDecoder().raw_decode(example)

    answer = schema.model_validate(parsed, strict=True)

    # Every key of the example is one the model class reads
    assert answer.model_dump(by_alias=True) == parsed


def test_prompt_contains_candidates_and_query() -> None:
    candidates = [Document(page_content="id=1, name=Kyiv"), Document(page_content="id=2")]

    [message] = build_search_messages("Location 'Kyiv'", candidates)

    assert message.type == "human"
    assert message.text.endswith("Context:id=1, name=Kyiv\n\nid=2\nQuestion: Location 'Kyiv'\n")
    assert '"cityId": 1840034016' in message.text
    assert "return all of them" in message.text
    assert "{contents}" not in message.text


def test_braces_in_location_name_are_kept_as_is() -> None:
    query = "Location '{contents} {x}'"

    [message] = build_search_messages(query, [Document(page_content="id=1")])

    assert message.text.endswith(f"Question: {query}\n")
