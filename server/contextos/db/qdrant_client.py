from __future__ import annotations

import asyncio
from typing import Iterable, List, Optional
from urllib.parse import urlparse, urlunparse

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels


def _normalize_http_endpoint(raw_url: str) -> str:
    if not raw_url:
        return "http://localhost:6333"
    parsed = urlparse(raw_url)
    scheme = parsed.scheme or "http"
    host = parsed.hostname or parsed.path or "localhost"
    port = parsed.port

    if scheme in {"grpc", "grpcs"}:
        scheme = "https" if scheme == "grpcs" else "http"
        if port is None:
            port = 6333

    if port == 6334:
        port = 6333

    netloc = host if port is None else f"{host}:{port}"
    return urlunparse((scheme, netloc, "", "", "", ""))


class QdrantStore:
    def __init__(self, url: str, default_collection: Optional[str] = None) -> None:
        self.default_collection = default_collection
        endpoint = _normalize_http_endpoint(url)
        self.client = QdrantClient(
            url=endpoint, prefer_grpc=False, check_compatibility=False
        )

    async def collection_exists(self, collection: Optional[str] = None) -> bool:
        coll = collection or self.default_collection
        if not coll:
            raise ValueError("Collection name must be provided")
        return await asyncio.to_thread(self.client.collection_exists, coll)

    async def ensure_collection(
        self, collection: Optional[str], vector_size: int
    ) -> None:
        coll = collection or self.default_collection
        if not coll:
            raise ValueError("Collection name must be provided")

        exists = await self.collection_exists(coll)
        if exists:
            return

        await asyncio.to_thread(
            self.client.create_collection,
            collection_name=coll,
            vectors_config=qmodels.VectorParams(
                size=vector_size, distance=qmodels.Distance.COSINE
            ),
        )

    async def upsert(
        self,
        collection: Optional[str],
        points: Iterable[qmodels.PointStruct],
    ) -> None:
        coll = collection or self.default_collection
        if not coll:
            raise ValueError("Collection name must be provided")
        payload = list(points)
        await asyncio.to_thread(
            self.client.upsert,
            collection_name=coll,
            points=payload,
        )

    async def search(
        self,
        collection: Optional[str],
        query_vector: List[float],
        limit: int,
        score_threshold: Optional[float] = None,
    ) -> List[qmodels.ScoredPoint]:
        coll = collection or self.default_collection
        if not coll:
            raise ValueError("Collection name must be provided")
        return await asyncio.to_thread(
            self.client.search,
            collection_name=coll,
            query_vector=query_vector,
            limit=limit,
            score_threshold=score_threshold,
            with_payload=True,
        )


__all__ = ["QdrantStore"]
