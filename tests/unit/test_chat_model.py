import pytest

from location_mapper.config import Settings
from location_mapper.llm.chains import create_chat_model


def test_request_uses_configured_parameters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DB_USERNAME", "test-user")
    monkeypatch.setenv("DB_PASSWORD", "test-password")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    model = create_chat_model(Settings(_env_file=None))

    payload = model._get_request_payload("Kyiv")

    assert payload["model"] == "gpt-4o-mini"
    assert payload["temperature"] == 0.2
    assert payload["max_completion_tokens"] == 2000
    assert model.request_timeout == 60
