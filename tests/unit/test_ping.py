from fastapi.testclient import TestClient

from location_mapper.main import app


def test_ping() -> None:
    response = TestClient(app).get("/ping")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
