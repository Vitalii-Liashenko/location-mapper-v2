from langchain_core.documents import Document

from location_mapper.llm.prompts import build_search_messages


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
