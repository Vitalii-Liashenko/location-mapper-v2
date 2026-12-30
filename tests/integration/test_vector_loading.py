from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from langchain_chroma import Chroma
from langchain_core.embeddings import DeterministicFakeEmbedding

from location_mapper.api.security import require_admin
from location_mapper.dependencies import get_vector_loading_service
from location_mapper.main import app
from location_mapper.services.embedding import VectorLoadingService
from location_mapper.services.matching import find_candidates
from location_mapper.vectorstore.chroma import create_vector_store

DATA = Path(__file__).parents[1] / "data"


@pytest.fixture
def store(chroma_url: str) -> Iterator[Chroma]:
    store = create_vector_store(chroma_url, DeterministicFakeEmbedding(size=8))
    yield store
    store.delete_collection()


@pytest.fixture
def client(store: Chroma) -> Iterator[TestClient]:
    service = VectorLoadingService(store, DATA / "test_worldcities.csv")
    app.dependency_overrides[get_vector_loading_service] = lambda: service
    app.dependency_overrides[require_admin] = lambda: None
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_endpoint_loads_cities_without_duplicates(client: TestClient, store: Chroma) -> None:
    for _ in range(2):
        response = client.post("/admin/api/vector-db/load/cities")
        assert (response.status_code, response.content) == (201, b"")

    documents = store.get()
    assert sorted(documents["ids"]) == ["1", "2", "3"]
    assert {"countryIso2Code": "GB"} in documents["metadatas"]


def test_loads_all_cities_across_batches(store: Chroma, tmp_path: Path) -> None:
    header = "city,city_ascii,lat,lng,country,iso2,iso3,admin_name,capital,population,id"
    rows = [f"City{i},City{i},1.0,2.0,Germany,DE,DEU,,,,{i}" for i in range(1, 251)]
    path = tmp_path / "cities.csv"
    path.write_text("\n".join([header, *rows]), encoding="utf-8")

    VectorLoadingService(store, path).load_cities()

    assert len(store.get()["ids"]) == 250


@pytest.mark.parametrize(("country", "expected"), [("GB", ["2"]), ("gb", ["2"]), ("FR", [])])
def test_search_is_limited_to_country(store: Chroma, country: str, expected: list[str]) -> None:
    VectorLoadingService(store, DATA / "test_worldcities.csv").load_cities()

    assert [document.id for document in find_candidates(store, "London", country)] == expected
