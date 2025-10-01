from __future__ import annotations

from typing import Any, Dict, List

from fastapi.testclient import TestClient

from contextos.core.types import Chunk, ChunkMetadata, SearchResult, ToolDescriptor
from contextos.mcp.server import create_app, get_manager


class DummyManager:
    def list_tools(self) -> List[ToolDescriptor]:
        return [
            ToolDescriptor(name="project.info", description="info", schema={}),
            ToolDescriptor(name="project.query", description="query", schema={}),
        ]

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        if name == "project.info":
            return {"project": {"id": "demo", "name": "Demo", "tags": []}}
        if name == "project.query":
            chunk = Chunk(
                id="1",
                project_id="demo",
                content="example",
                metadata=ChunkMetadata(
                    file_path="demo.txt",
                    chunk_type="doc",
                    language=None,
                    tags=[],
                    created_at=0,
                    line_start=None,
                    line_end=None,
                    file_hash="abc",
                ),
            )
            return {"results": [SearchResult(chunk=chunk, score=0.9).model_dump()]}
        raise ValueError(name)


def test_tool_list_endpoint() -> None:
    app = create_app()
    app.dependency_overrides[get_manager] = lambda: DummyManager()

    client = TestClient(app)
    response = client.get("/mcp/tools/list")
    assert response.status_code == 200
    data = response.json()
    assert len(data["tools"]) == 2


def test_tool_call_endpoint() -> None:
    app = create_app()
    app.dependency_overrides[get_manager] = lambda: DummyManager()

    client = TestClient(app)
    response = client.post(
        "/mcp/tools/call",
        json={"name": "project.query", "arguments": {"query": "demo"}},
    )
    assert response.status_code == 200
    data = response.json()
    assert "results" in data["result"]
    assert data["result"]["results"][0]["chunk"]["content"] == "example"
