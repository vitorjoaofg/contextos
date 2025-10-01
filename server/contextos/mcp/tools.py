from __future__ import annotations

from typing import Any, Dict, List

from fastapi import HTTPException

from contextos.core.config import ProjectConfig, ServerSettings, load_project_config
from contextos.core.embeddings import EMBEDDING_DIMENSION, EmbeddingProvider
from contextos.core.types import Chunk, SearchResult, ToolDescriptor
from contextos.db.qdrant_client import QdrantRepository


class ToolManager:
    def __init__(self, settings: ServerSettings) -> None:
        self.settings = settings
        self.project_config: ProjectConfig = load_project_config(settings.config_path)
        providers = self.project_config.providers
        self.embeddings = EmbeddingProvider(
            providers.embeddings.model,
            providers.embeddings.api_key_env,
        )
        self.qdrant = QdrantRepository(
            url=providers.vector_store.url,
            collection=providers.vector_store.collection,
        )

    def list_tools(self) -> List[ToolDescriptor]:
        return [
            ToolDescriptor(
                name="project.info",
                description="Return project metadata and retrieval configuration.",
                schema={"type": "object", "properties": {}},
            ),
            ToolDescriptor(
                name="project.query",
                description="Search indexed chunks for the provided query string.",
                schema={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "top_k": {"type": "integer", "default": self.project_config.retrieval.top_k},
                    },
                    "required": ["query"],
                },
            ),
        ]

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        if name == "project.info":
            return self._tool_project_info()
        if name == "project.query":
            return self._tool_project_query(arguments)
        raise HTTPException(status_code=404, detail=f"Unknown tool: {name}")

    def _tool_project_info(self) -> Dict[str, Any]:
        config = self.project_config
        return {
            "project": config.project.model_dump(),
            "retrieval": config.retrieval.model_dump(),
            "providers": config.providers.model_dump(),
        }

    def _tool_project_query(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        query = arguments.get("query")
        if not query:
            raise HTTPException(status_code=400, detail="query argument is required")

        top_k = int(arguments.get("top_k") or self.project_config.retrieval.top_k)

        embeddings = self.embeddings.embed_texts([query])
        if not embeddings:
            return {"results": []}

        vector = embeddings[0]
        self.qdrant.ensure_collection(len(vector) or EMBEDDING_DIMENSION)
        threshold = self.project_config.retrieval.min_score
        if threshold is not None and threshold <= 0:
            threshold = None

        results = self.qdrant.search(
            embedding=vector,
            top_k=top_k,
            score_threshold=threshold,
        )

        payload_results: List[SearchResult] = []
        for point in results:
            payload = point.payload or {}
            chunk_data = payload.get("chunk")
            if not isinstance(chunk_data, dict):
                continue
            chunk = Chunk.model_validate(chunk_data)
            payload_results.append(SearchResult(chunk=chunk, score=point.score))

        return {
            "results": [result.model_dump() for result in payload_results],
        }
