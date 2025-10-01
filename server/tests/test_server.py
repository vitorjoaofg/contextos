from __future__ import annotations

from typing import Any, Dict, List

import pytest
from fastapi.testclient import TestClient

from contextos.core.types import Chunk, ChunkMetadata, ContextBundle, SearchResult
from contextos.mcp.protocol import ContextBundleRequest, ContextSearchRequest, MCPToolCall, MCPToolResult, ProjectInfoRequest
from contextos.mcp.server import create_app, get_tools
from contextos.mcp.tools import MCPTools


class DummyTools(MCPTools):
    def __init__(self) -> None:  # type: ignore[override]
        pass

    async def list_tools(self) -> List:
        return []

    async def _embed(self, texts: List[str]) -> List[List[float]]:  # pragma: no cover
        return [[0.0] * 1536 for _ in texts]

    async def context_bundle(self, request: ContextBundleRequest) -> ContextBundle:  # type: ignore[override]
        chunk = Chunk(
            id="1",
            project_id="demo",
            content="example",
            metadata=ChunkMetadata(
                file_path="demo.txt",
                chunk_type="doc",
                language="text",
                tags=[],
                created_at=0,
                line_start=0,
                line_end=1,
                file_hash="hash",
            ),
        )
        return ContextBundle(
            project_id="demo",
            task=request.task,
            results=[SearchResult(chunk=chunk, score=0.9)],
            summary="Found 1 relevant chunks across 1 files",
            todos=["TODO: implement"],
        )

    async def context_search(self, request: ContextSearchRequest) -> List[SearchResult]:  # type: ignore[override]
        chunk = Chunk(
            id="1",
            project_id="demo",
            content="example",
            metadata=ChunkMetadata(
                file_path="demo.txt",
                chunk_type="doc",
                language="text",
                tags=[],
                created_at=0,
                line_start=0,
                line_end=1,
                file_hash="hash",
            ),
        )
        return [SearchResult(chunk=chunk, score=0.9)]

    async def project_info(self, request: ProjectInfoRequest) -> dict:  # type: ignore[override]
        return {"project": {"id": request.project_id or "demo"}}

    async def handle_call(self, call: MCPToolCall) -> MCPToolResult:  # type: ignore[override]
        if call.name == "context.bundle":
            bundle = await self.context_bundle(ContextBundleRequest(task="demo"))
            return MCPToolResult(content=[{"type": "text", "text": bundle.summary}])
        if call.name == "context.search":
            results = await self.context_search(ContextSearchRequest(query="demo"))
            return MCPToolResult(content=[{"type": "text", "text": str(results[0].chunk.content)}])
        return MCPToolResult(content=[{"type": "text", "text": "info"}])


@pytest.fixture()
def client() -> TestClient:
    app = create_app()
    app.dependency_overrides[get_tools] = lambda: DummyTools()
    return TestClient(app)


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_tool_list_endpoint(client: TestClient, monkeypatch) -> None:
    async def fake_list_tools(self) -> List:  # type: ignore[override]
        return []

    monkeypatch.setattr(DummyTools, "list_tools", fake_list_tools)
    response = client.get("/mcp/tools/list")
    assert response.status_code == 200
    assert "tools" in response.json()


def test_context_search_endpoint(client: TestClient) -> None:
    response = client.post(
        "/mcp/tools/call",
        json={"name": "context.search", "arguments": {"query": "demo"}},
    )
    assert response.status_code == 200
    assert response.json()["content"][0]["text"] == "example"


def test_context_bundle_endpoint(client: TestClient) -> None:
    response = client.post(
        "/mcp/tools/call",
        json={"name": "context.bundle", "arguments": {"task": "demo"}},
    )
    assert response.status_code == 200
    assert "Found 1 relevant chunks" in response.json()["content"][0]["text"]
