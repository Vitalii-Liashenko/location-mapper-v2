from collections.abc import Iterator

import pytest
from testcontainers.core.container import DockerContainer
from testcontainers.core.wait_strategies import HttpWaitStrategy

from location_mapper.vectorstore.chroma import COLLECTION_NAME, create_client, ensure_collection

# Той самий образ, що й у docker-compose.yml
IMAGE = "chromadb/chroma:1.5.9"


@pytest.fixture(scope="module")
def chroma_url() -> Iterator[str]:
    container = (
        DockerContainer(IMAGE)
        .with_exposed_ports(8000)
        .waiting_for(HttpWaitStrategy(8000, "/api/v2/heartbeat"))
    )
    with container:
        yield f"http://{container.get_container_host_ip()}:{container.get_exposed_port(8000)}"


def test_client_connects_and_creates_collection_once(chroma_url: str) -> None:
    client = create_client(chroma_url)

    first = ensure_collection(client)
    second = ensure_collection(client)

    assert first.id == second.id
    assert [collection.name for collection in client.list_collections()] == [COLLECTION_NAME]
