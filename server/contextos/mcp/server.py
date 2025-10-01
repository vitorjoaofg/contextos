from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, List

from fastapi import Depends, FastAPI
from pydantic import BaseModel, Field

from contextos.core.embeddings import EMBEDDING_DIMENSION
from contextos.core.types import SearchResult, ToolDescriptor
from contextos.core.config import ServerSettings
from contextos.mcp.tools import ToolManager


class ToolListResponse(BaseModel):
    tools: List[ToolDescriptor]


class ToolCallRequest(BaseModel):
    name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)


class ToolCallResponse(BaseModel):
    result: Dict[str, Any]


class QueryRequest(BaseModel):
    query: str
    top_k: int = 10


class QueryResponse(BaseModel):
    results: List[SearchResult]


@lru_cache(maxsize=1)
def get_manager() -> ToolManager:
    settings = ServerSettings()
    manager = ToolManager(settings)
    manager.qdrant.ensure_collection(EMBEDDING_DIMENSION)
    return manager


def create_app() -> FastAPI:
    app = FastAPI(title="ContextOS Server", version="0.1.0")

    @app.get("/health")
    def health() -> Dict[str, str]:
        return {"status": "ok"}

    @app.get("/mcp/tools/list", response_model=ToolListResponse)
    def mcp_list_tools(manager: ToolManager = Depends(get_manager)) -> ToolListResponse:
        return ToolListResponse(tools=manager.list_tools())

    @app.post("/mcp/tools/call", response_model=ToolCallResponse)
    def mcp_call_tool(
        payload: ToolCallRequest,
        manager: ToolManager = Depends(get_manager),
    ) -> ToolCallResponse:
        result = manager.call_tool(payload.name, payload.arguments)
        return ToolCallResponse(result=result)

    @app.post("/api/query", response_model=QueryResponse)
    def api_query(
        payload: QueryRequest,
        manager: ToolManager = Depends(get_manager),
    ) -> QueryResponse:
        result = manager.call_tool(
            "project.query",
            {"query": payload.query, "top_k": payload.top_k},
        )
        search_results = [SearchResult.model_validate(item) for item in result.get("results", [])]
        return QueryResponse(results=search_results)

    return app


app = create_app()
