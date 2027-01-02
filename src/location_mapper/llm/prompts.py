from langchain_core.documents import Document
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

SEARCH_PROMPT = """\
You are expert at geography. Try to match given location name and its country code in iso2 \
format with city id this location belongs to from additional context.
Return a JSON object whose field 'matches' is an array of the matches.
In case you can match the location to city id return city id from additional context in field \
'cityId' and return your confidence about matching result in field 'confidence'.
Confidence should be a number between 0 and 1, where 1 means you are 100% sure about the match.
When you have multiple possible matches, return all of them with confidence for each match.
Return every city from the context whose name or nameAscii matches the location name, \
even if it is misspelled, \
including cities in different countries and cities sharing the same name.
The context may also give a city's 'region' and 'population'. First choose the cities by \
their names only, as described above. A region named in the location name raises the \
confidence of the chosen cities in that region. Never add a city because of its region or \
population.
Use the following pieces of context to answer the question at the end.
If you don't know the answer, return an empty 'matches' array. Don't try to make up an answer.

Example of response:
 {
    "matches": [
      {
        "cityId": 1840034016,
        "confidence": 0.95
      },
      {
        "cityId": 1250015082,
        "confidence": 0.89
      }
    ]
 }

Context:{contents}
Question: {userMessage}
"""

VARIANTS_PROMPT = """\
You are expert at geography. Try to guess to which city belongs given location name and its \
country code in iso2 format.
Return a JSON object whose field 'variants' is an array of the cities you think it could be.
Return city in field 'city' and its country code in iso2 format in field \
'countryIso2Code'.Also, return your confidence about result in field 'confidence'.
Confidence should be a number between 0 and 1, where 1 means you are 100% sure about the match. \
When you have multiple possible matches, return all of them with confidence for each match.
If you don't know the answer, return an empty 'variants' array. Don't try to make up an answer.

Example of response:
 {
    "variants": [
      {
        "city": "New York",
        "countryIso2Code": "US",
        "confidence": 0.95
      },
      {
        "city": "Kyiv",
        "countryIso2Code": "UA",
        "confidence": 0.89
      }
    ]
 }
"""


def build_search_messages(query: str, candidates: list[Document]) -> list[BaseMessage]:
    # str.replace, not format: the JSON example contains curly braces.
    # The query is inserted last, so placeholders in a location name are not expanded.
    contents = "\n\n".join(document.page_content for document in candidates)
    prompt = SEARCH_PROMPT.replace("{contents}", contents).replace("{userMessage}", query)
    return [HumanMessage(prompt)]


def build_variants_messages(query: str) -> list[BaseMessage]:
    return [SystemMessage(VARIANTS_PROMPT), HumanMessage(query)]
