from location_mapper.vectorstore.chroma import COLLECTION_NAME, create_client, ensure_collection


def test_client_connects_and_creates_collection_once(chroma_url: str) -> None:
    client = create_client(chroma_url)

    first = ensure_collection(client)
    second = ensure_collection(client)

    assert first.id == second.id
    assert [collection.name for collection in client.list_collections()] == [COLLECTION_NAME]
