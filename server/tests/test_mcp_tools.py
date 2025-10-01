from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, List

import pytest

from contextos.core.config import ServerSettings
from contextos.core.types import Chunk, ChunkMetadata, SearchResult
from contextos.mcp.protocol import ContextBundleRequest, ContextSearchRequest, MCPToolCall
from contextos.mcp.tools import MCPTools


class DummyEmbeddings:
    def mock_mode(self) -> bool:
        return True

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        return [[0.0] * 1536 for _ in texts]


class DummyPoint:
    def __init__(self, chunk: Chunk, score: float) -> None:
        self.payload = {"chunk": chunk.model_dump()}
        self.score = score


class DummyVectorStore:
    def __init__(self, results: List[DummyPoint]) -> None:
        self._results = results

    async def collection_exists(self, collection: str | None = None) -> bool:  # type: ignore[override]
        return collection == "test-project"

    async def search(
        self,
        collection: str | None,
        query_vector: List[float],
        limit: int,
        score_threshold: float | None = None,
    ) -> List[DummyPoint]:  # type: ignore[override]
        if collection != "test-project":
            return []
        return self._results[:limit]


@pytest.fixture()
def test_config(tmp_path: Path) -> Path:
    config = {
        "version": 1,
        "project": {"id": "test-project", "name": "Test Project", "tags": []},
        "ingest": {
            "paths": ["src/**/*"],
            "exclude": [],
            "chunking": {"max_chunk_size": 1000, "overlap": 100},
        },
        "retrieval": {"top_k": 5, "min_score": 0.0},
        "providers": {
            "embeddings": {
                "provider": "mock",
                "model": "mock-model",
                "api_key_env": "OPENAI_API_KEY",
            },
            "vector_store": {
                "provider": "qdrant",
                "url": "http://localhost:6333",
                "collection": "test-project",
            },
        },
    }
    path = tmp_path / ".contextos.yaml"
    import yaml

    path.write_text(yaml.safe_dump(config))
    return path


@pytest.fixture()
def sample_chunk() -> Chunk:
    return Chunk(
        id="1",
        project_id="test-project",
        content="def fn():\n    pass  # TODO implement",
        metadata=ChunkMetadata(
            file_path="src/main.py",
            chunk_type="code",
            language="python",
            tags=[],
            created_at=0,
            line_start=0,
            line_end=10,
            file_hash="abc",
        ),
    )


@pytest.fixture()
def tools(test_config: Path, sample_chunk: Chunk) -> MCPTools:
    settings = ServerSettings(config_path=test_config)
    instance = MCPTools(settings)
    instance.embeddings = DummyEmbeddings()
    instance.vector_store = DummyVectorStore([DummyPoint(sample_chunk, 0.9)])
    return instance


@pytest.mark.asyncio
async def test_context_bundle_basic(tools: MCPTools) -> None:
    request = ContextBundleRequest(
        task="implement authentication", project_id="test-project", resume=True
    )
    bundle = await tools.context_bundle(request)
    assert bundle.project_id == "test-project"
    assert bundle.results
    assert "src/main.py" in bundle.summary
    assert bundle.todos == ["pass  # TODO implement"]


@pytest.mark.asyncio
async def test_context_search_basic(tools: MCPTools) -> None:
    request = ContextSearchRequest(query="authentication", project_id="test-project", k=1)
    results = await tools.context_search(request)
    assert len(results) == 1
    assert results[0].chunk.metadata.file_path == "src/main.py"


def test_generate_summary_empty(tools: MCPTools) -> None:
    assert tools._generate_summary([]) == "No relevant context found"


def test_extract_todos_empty(tools: MCPTools) -> None:
    assert tools._extract_todos([]) == []


@pytest.mark.asyncio
async def test_handle_call_unknown_tool(tools: MCPTools) -> None:
    result = await tools.handle_call(MCPToolCall(name="unknown", arguments={}))
    assert result.isError is True
