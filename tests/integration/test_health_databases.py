from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from location_mapper.config import get_settings
from location_mapper.dependencies import get_engine
from location_mapper.main import app

# Nothing listens on port 1
CLOSED_PORT = "1"


@pytest.fixture
def databases(engine: Engine, chroma_url: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """App settings point to the test containers."""
    url = engine.url
    monkeypatch.setenv("DB_HOST", str(url.host))
    monkeypatch.setenv("DB_PORT", str(url.port))
    monkeypatch.setenv("DB_NAME", str(url.database))
    monkeypatch.setenv("DB_USERNAME", str(url.username))
    monkeypatch.setenv("DB_PASSWORD", str(url.password))
    monkeypatch.setenv("CHROMA_URL", chroma_url)
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield
    get_settings.cache_clear()
    get_engine.cache_clear()


def test_health_is_ok_with_both_databases(databases: None) -> None:
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json()["checks"] == {"postgres": "ok", "chroma": "ok"}


@pytest.mark.parametrize(
    ("variable", "value", "unavailable"),
    [
        ("DB_PORT", CLOSED_PORT, "postgres"),
        ("CHROMA_URL", f"http://127.0.0.1:{CLOSED_PORT}", "chroma"),
    ],
)
def test_health_is_503_when_a_database_is_unavailable(
    databases: None,
    monkeypatch: pytest.MonkeyPatch,
    variable: str,
    value: str,
    unavailable: str,
) -> None:
    monkeypatch.setenv(variable, value)
    get_settings.cache_clear()
    get_engine.cache_clear()

    response = TestClient(app).get("/health")

    assert response.status_code == 503
    checks = response.json()["checks"]
    assert checks.pop(unavailable) == "unavailable"
    assert list(checks.values()) == ["ok"]
