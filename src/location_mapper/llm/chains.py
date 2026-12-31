import logging
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_openai import ChatOpenAI
from openai import (
    ContentFilterFinishReasonError,
    LengthFinishReasonError,
    pydantic_function_tool,
)
from pydantic import BaseModel, ValidationError

from location_mapper.config import Settings

logger = logging.getLogger(__name__)

ATTEMPTS = 2


class LlmResponseError(Exception):
    """The model gave no valid answer in `ATTEMPTS` attempts."""


def create_chat_model(settings: Settings) -> ChatOpenAI:
    return ChatOpenAI(
        model=settings.chat_model,
        temperature=settings.chat_temperature,
        max_completion_tokens=settings.chat_max_tokens,
        timeout=settings.chat_timeout_seconds,
        openai_api_key=settings.openai_api_key,
    )


def response_format(schema: type[BaseModel]) -> dict[str, Any]:
    """Structured output parameter that makes OpenAI follow the JSON schema of the model class."""
    # The SDK's public way to get a schema that meets the strict mode requirements
    parameters = dict(pydantic_function_tool(schema)["function"]["parameters"])
    # The class docstring is written for developers, not for the LLM
    parameters.pop("description", None)
    return {
        "type": "json_schema",
        "json_schema": {"name": schema.__name__, "strict": True, "schema": parameters},
    }


def ask[T: BaseModel](chat_model: BaseChatModel, messages: list[BaseMessage], schema: type[T]) -> T:
    """Model answer as `schema`; an invalid one is requested again.

    API errors are not repeated here: the OpenAI client has already done that.
    """
    for attempt in range(1, ATTEMPTS + 1):
        try:
            answer = chat_model.invoke(messages, response_format=response_format(schema))
            return schema.model_validate_json(answer.text)
        except (ValidationError, LengthFinishReasonError, ContentFilterFinishReasonError) as error:
            logger.warning(
                "Invalid LLM answer for %s, attempt %d of %d: %s",
                schema.__name__,
                attempt,
                ATTEMPTS,
                _reason(error),
            )
    raise LlmResponseError(f"No valid {schema.__name__} in {ATTEMPTS} attempts")


def _reason(error: Exception) -> str:
    """Cause for the log, without the content of the answer."""
    if isinstance(error, ValidationError):
        return "; ".join(
            f"{'.'.join(map(str, item['loc'])) or 'answer'}: {item['type']}"
            for item in error.errors(include_input=False, include_url=False)
        )
    return type(error).__name__
