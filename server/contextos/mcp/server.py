from __future__ import annotations

import json
from functools import lru_cache

from fastapi import Depends, FastAPI

from contextos.core.types import SearchResult
from contextos.core.config import ServerSettings
from contextos.mcp.protocol import (
    ContextBundleRequest,
    ContextSearchRequest,
    MCPToolCall,
    MCPToolResult,
)
from contextos.mcp.tools import MCPTools


@lru_cache(maxsize=1)
def get_tools() -> MCPTools:
    settings = ServerSettings()
    return MCPTools(settings)


def create_app() -> FastAPI:
    app = FastAPI(title="ContextOS Server", version="0.1.0")

    @app.get("/health")
    async def health() -> dict:
        return {"status": "healthy"}

    @app.get("/mcp/tools/list")
    async def list_tools(tools: MCPTools = Depends(get_tools)) -> dict:
        descriptors = await tools.list_tools()
        payload = []
        for descriptor in descriptors:
            payload.append(
                {
                    "name": descriptor.name,
                    "description": descriptor.description,
                    "inputSchema": descriptor.schema_,
                }
            )
        return {"tools": payload}

    @app.post("/mcp/tools/call")
    async def call_tool(
        call: MCPToolCall,
        tools: MCPTools = Depends(get_tools),
    ) -> MCPToolResult:
        return await tools.handle_call(call)

    @app.post("/api/query")
    async def api_query(
        payload: ContextSearchRequest,
        tools: MCPTools = Depends(get_tools),
    ) -> dict:
        results = await tools.context_search(payload)
        return {
            "results": [SearchResult.model_validate(r).model_dump() for r in results]
        }

    @app.post("/api/bundle")
    async def api_bundle(
        payload: ContextBundleRequest,
        tools: MCPTools = Depends(get_tools),
    ) -> dict:
        bundle = await tools.context_bundle(payload)
        resources = [
            {
                "type": "text",
                "resource": {
                    "title": result.chunk.metadata.file_path,
                    "text": result.chunk.content,
                    "metadata": result.chunk.metadata.model_dump(),
                },
            }
            for result in bundle.results
        ]
        return {
            "bundle": json.loads(bundle.model_dump_json()),
            "resources": resources,
        }

    return app


app = create_app()
