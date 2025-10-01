from __future__ import annotations

import hashlib
import os
from typing import List, Optional

from openai import OpenAI

MOCK_FLAG = "CONTEXTOS_USE_MOCK_EMBEDDINGS"
EMBEDDING_DIMENSION = 1536


class EmbeddingProvider:
    def __init__(self, model: str, api_key_env: str) -> None:
        self.model = model
        self.api_key_env = api_key_env
        self._client: Optional[OpenAI] = None

    @staticmethod
    def mock_mode() -> bool:
        value = os.getenv(MOCK_FLAG, "0")
        return value == "1" or value.lower() == "true"

    def _ensure_client(self) -> OpenAI:
        if self._client is None:
            api_key = os.getenv(self.api_key_env)
            if not api_key:
                raise RuntimeError(
                    f"API key environment variable {self.api_key_env} is not set"
                )
            self._client = OpenAI(api_key=api_key)
        return self._client

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        if self.mock_mode():
            return [_generate_mock_embedding(text) for text in texts]

        client = self._ensure_client()
        response = client.embeddings.create(model=self.model, input=texts)
        return [item.embedding for item in response.data]


def _generate_mock_embedding(text: str) -> List[float]:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    state = 0
    for idx in range(0, len(digest), 8):
        chunk = digest[idx : idx + 8]
        padded = chunk.ljust(8, b"\0")
        state ^= int.from_bytes(padded, "little")

    values: List[float] = []
    current = state
    for i in range(EMBEDDING_DIMENSION):
        current = (
            current * 6364136223846793005 + 1442695040888963407 + i
        ) & 0xFFFFFFFFFFFFFFFF
        normalized = ((current >> 11) & ((1 << 53) - 1)) / float(1 << 53)
        values.append(normalized * 2.0 - 1.0)

    return values
