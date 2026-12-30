"""Перенесений CsvDataLoaderServiceIntegrationTest з Java-версії та перевірки ендпоінтів."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from location_mapper.api.security import require_admin
from location_mapper.dependencies import get_data_loading_service
from location_mapper.main import app
from location_mapper.services.data_loading import DataLoadingService

DATA = Path(__file__).parents[1] / "data"

COUNTRIES = [("DE", "Germany"), ("GB", "United Kingdom"), ("US", "United States")]
CITIES = [
    (1, "New York", "New York", "US", "40.7128", "-74.0060"),
    (2, "London", "London", "GB", "51.5074", "-0.1278"),
    (3, "Berlin", "Berlin", "DE", "52.5200", "13.4050"),
]


@pytest.fixture
def service(migrated_engine: Engine) -> DataLoadingService:
    return DataLoadingService(
        migrated_engine, DATA / "test_country_code.csv", DATA / "test_worldcities.csv"
    )


@pytest.fixture
def client(service: DataLoadingService) -> Iterator[TestClient]:
    app.dependency_overrides[get_data_loading_service] = lambda: service
    app.dependency_overrides[require_admin] = lambda: None
    yield TestClient(app)
    app.dependency_overrides.clear()


def countries_in(engine: Engine) -> list[tuple[Any, ...]]:
    query = "SELECT iso_2_code, name FROM country ORDER BY iso_2_code"
    with engine.connect() as connection:
        return [tuple(row) for row in connection.execute(text(query))]


def cities_in(engine: Engine) -> list[tuple[Any, ...]]:
    query = "SELECT id, name, name_ascii, country_iso_2_code, lat, lng FROM city ORDER BY id"
    with engine.connect() as connection:
        return [tuple(row) for row in connection.execute(text(query))]


def test_loads_countries_from_csv(service: DataLoadingService, migrated_engine: Engine) -> None:
    service.load_countries()

    assert countries_in(migrated_engine) == COUNTRIES


def test_loads_cities_from_csv(service: DataLoadingService, migrated_engine: Engine) -> None:
    service.load_cities()

    assert cities_in(migrated_engine) == CITIES


def test_countries_endpoint_returns_201(client: TestClient, migrated_engine: Engine) -> None:
    response = client.post("/admin/api/sql-db/load/countries")

    assert (response.status_code, response.content) == (201, b"")
    assert countries_in(migrated_engine) == COUNTRIES


def test_cities_endpoint_returns_201_on_repeated_load(
    client: TestClient, migrated_engine: Engine
) -> None:
    for _ in range(2):
        response = client.post("/admin/api/sql-db/load/cities")
        assert (response.status_code, response.content) == (201, b"")

    assert cities_in(migrated_engine) == CITIES


@pytest.mark.parametrize(
    "content",
    [
        "description,iso_alpha_two_code\n",
        "description,iso_alpha_two_code\nUkraine,UA\nbroken,X\n",
    ],
)
def test_bad_file_fails_and_saves_nothing(
    migrated_engine: Engine, tmp_path: Path, content: str
) -> None:
    path = tmp_path / "countries.csv"
    path.write_text(content, encoding="utf-8")
    service = DataLoadingService(migrated_engine, path, path)

    with pytest.raises(ValueError):
        service.load_countries()

    assert countries_in(migrated_engine) == []
