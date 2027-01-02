import pytest

from location_mapper.config import Settings


@pytest.fixture(autouse=True)
def fake_secrets(monkeypatch: pytest.MonkeyPatch) -> None:
    # Required fields with no value in config.toml; tests need no real secrets
    monkeypatch.setenv("DB_USERNAME", "test-user")
    monkeypatch.setenv("DB_PASSWORD", "test-password")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")


def test_env_variable_overrides_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_PORT", "9000")

    assert Settings(_env_file=None).app_port == 9000


def test_values_are_read_from_config_file(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APP_PORT", raising=False)

    assert Settings(_env_file=None).app_port == 8082


def test_collection_can_be_overridden(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CHROMA_COLLECTION", "another")

    assert Settings(_env_file=None).chroma_collection == "another"
