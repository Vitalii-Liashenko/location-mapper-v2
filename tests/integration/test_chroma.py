from langchain_core.embeddings import DeterministicFakeEmbedding

from location_mapper.vectorstore.chroma import create_client, create_vector_store


def test_vector_store_creates_the_collection_once(chroma_url: str) -> None:
    embeddings = DeterministicFakeEmbedding(size=8)
    create_vector_store(chroma_url, "cities", embeddings).add_texts(["London"], ids=["1"])

    store = create_vector_store(chroma_url, "cities", embeddings)

    assert store.get()["ids"] == ["1"]
    collections = create_client(chroma_url).list_collections()
    assert [collection.name for collection in collections] == ["cities"]
    store.delete_collection()
