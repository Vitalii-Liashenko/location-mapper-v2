from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from location_mapper.config import Settings, get_settings
from location_mapper.dependencies import get_data_loading_service, get_vector_loading_service
from location_mapper.main import app

ENDPOINTS = [
    "/admin/api/sql-db/load/countries",
    "/admin/api/sql-db/load/cities",
    "/admin/api/vector-db/load/cities",
]


class SpyService:
    calls = 0

    def load_countries(self) -> None:
        SpyService.calls += 1

    def load_cities(self) -> None:
        SpyService.calls += 1


@pytest.fixture
def configured_key() -> str:
    return "secret-key"


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, configured_key: str) -> Iterator[TestClient]:
    monkeypatch.setenv("DB_USERNAME", "test-user")
    monkeypatch.setenv("DB_PASSWORD", "test-password")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("ADMIN_API_KEY", configured_key)
    settings = Settings(_env_file=None)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_data_loading_service] = SpyService
    app.dependency_overrides[get_vector_loading_service] = SpyService
    SpyService.calls = 0
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.parametrize("url", ENDPOINTS)
@pytest.mark.parametrize("headers", [{}, {"X-Admin-Api-Key": "wrong"}])
def test_missing_or_wrong_key_is_rejected(
    client: TestClient, url: str, headers: dict[str, str]
) -> None:
    assert client.post(url, headers=headers).status_code == 401
    assert SpyService.calls == 0


@pytest.mark.parametrize("url", ENDPOINTS)
def test_correct_key_is_accepted(client: TestClient, url: str) -> None:
    assert client.post(url, headers={"X-Admin-Api-Key": "secret-key"}).status_code == 201
    assert SpyService.calls == 1


@pytest.mark.parametrize("configured_key", [""])
@pytest.mark.parametrize("url", ENDPOINTS)
def test_endpoints_are_disabled_without_configured_key(client: TestClient, url: str) -> None:
    assert client.post(url, headers={"X-Admin-Api-Key": ""}).status_code == 403
    assert SpyService.calls == 0
