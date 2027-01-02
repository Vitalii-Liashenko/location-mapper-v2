import logging
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from location_mapper.dependencies import get_health_checks
from location_mapper.main import app


@pytest.fixture(autouse=True)
def clear_overrides() -> Iterator[None]:
    yield
    app.dependency_overrides.clear()


def passing() -> None:
    pass


def failing() -> None:
    raise ConnectionError("password=secret")


@pytest.mark.parametrize(
    ("postgres_up", "chroma_up", "status_code"),
    [(True, True, 200), (False, True, 503), (True, False, 503), (False, False, 503)],
)
def test_health_reports_each_database(postgres_up: bool, chroma_up: bool, status_code: int) -> None:
    checks = {
        "postgres": passing if postgres_up else failing,
        "chroma": passing if chroma_up else failing,
    }
    app.dependency_overrides[get_health_checks] = lambda: checks

    response = TestClient(app).get("/health")

    assert response.status_code == status_code
    assert response.json() == {
        "status": "ok" if status_code == 200 else "unavailable",
        "checks": {
            "postgres": "ok" if postgres_up else "unavailable",
            "chroma": "ok" if chroma_up else "unavailable",
        },
    }


def test_failed_check_is_logged_without_the_error_message(
    caplog: pytest.LogCaptureFixture,
) -> None:
    app.dependency_overrides[get_health_checks] = lambda: {"postgres": failing}

    with caplog.at_level(logging.WARNING, logger="location_mapper"):
        TestClient(app).get("/health")

    assert "postgres failed: ConnectionError" in caplog.text
    assert "secret" not in caplog.text
