from __future__ import annotations

import asyncio
import pytest

from contextos.db.qdrant_client import QdrantStore


class FakeClient:
    def __init__(self) -> None:
        self.collections: set[str] = set()

    def collection_exists(self, name: str) -> bool:
        return name in self.collections

    def create_collection(self, collection_name: str, vectors_config) -> None:  # pylint: disable=unused-argument
        self.collections.add(collection_name)

    def delete_collection(self, collection_name: str) -> None:
        self.collections.discard(collection_name)

    def upsert(self, collection_name: str, points) -> None:  # pylint: disable=unused-argument
        pass

    def search(self, collection_name: str, query_vector, limit, score_threshold=None, with_payload=True):  # pylint: disable=unused-argument
        return []


@pytest.mark.asyncio
async def test_collection_exists_missing() -> None:
    store = QdrantStore(url="http://localhost:6333")
    store.client = FakeClient()
    exists = await store.collection_exists("nonexistent")
    assert exists is False


@pytest.mark.asyncio
async def test_search_empty_collection() -> None:
    store = QdrantStore(url="http://localhost:6333")
    fake = FakeClient()
    store.client = fake
    await store.ensure_collection("empty-collection", 1536)

    results = await store.search(
        collection="empty-collection",
        query_vector=[0.0] * 1536,
        limit=3,
    )
    assert results == []

    await asyncio.to_thread(fake.delete_collection, "empty-collection")
