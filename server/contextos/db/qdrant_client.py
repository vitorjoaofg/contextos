from __future__ import annotations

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


class QdrantRepository:
    def __init__(self, url: str, collection: str) -> None:
        self.collection = collection
        endpoint = _normalize_http_endpoint(url)
        self.client = QdrantClient(url=endpoint)

    def ensure_collection(self, vector_size: int) -> None:
        if self.client.collection_exists(self.collection):
            return

        self.client.create_collection(
            collection_name=self.collection,
            vectors_config=qmodels.VectorParams(size=vector_size, distance=qmodels.Distance.COSINE),
        )

    def upsert(self, points: Iterable[qmodels.PointStruct]) -> None:
        self.client.upsert(collection_name=self.collection, points=list(points))

    def search(
        self,
        embedding: List[float],
        top_k: int,
        score_threshold: Optional[float] = None,
    ) -> List[qmodels.ScoredPoint]:
        return self.client.search(
            collection_name=self.collection,
            query_vector=embedding,
            limit=top_k,
            score_threshold=score_threshold,
            with_payload=True,
        )
