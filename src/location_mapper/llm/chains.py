from langchain_openai import ChatOpenAI

from location_mapper.config import Settings


def create_chat_model(settings: Settings) -> ChatOpenAI:
    """Модель чату в JSON mode: у повідомленнях запиту має згадуватися слово JSON."""
    return ChatOpenAI(
        model=settings.chat_model,
        temperature=settings.chat_temperature,
        max_completion_tokens=settings.chat_max_tokens,
        timeout=settings.chat_timeout_seconds,
        openai_api_key=settings.openai_api_key,
        model_kwargs={"response_format": {"type": "json_object"}},
    )
