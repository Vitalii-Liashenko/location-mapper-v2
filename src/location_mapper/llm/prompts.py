from langchain_core.documents import Document
from langchain_core.messages import BaseMessage, HumanMessage

# Дослівно PROMPT_TEMPLATE з Java-версії (config/LangChainConfig.java)
SEARCH_PROMPT = """\
You are expert at geography. Try to match given location name and its country code in iso2 \
format with city id this location belongs to from additional context.
Return a JSON array with objects containing matches.
In case you can match the location to city id return city id from additional context in field \
'cityId' and return your confidence about matching result in field 'confidence'.
Confidence should be a number between 0 and 1, where 1 means you are 100% sure about the match.
Use the following pieces of context to answer the question at the end.
If you don't know the answer, just send empty response. Don't try to make up an answer.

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


def build_search_messages(query: str, candidates: list[Document]) -> list[BaseMessage]:
    # str.replace, а не format: у прикладі JSON є фігурні дужки.
    # Запит підставляється останнім, щоб плейсхолдери в назві локації не розкривались.
    contents = "\n\n".join(document.page_content for document in candidates)
    prompt = SEARCH_PROMPT.replace("{contents}", contents).replace("{userMessage}", query)
    return [HumanMessage(prompt)]
