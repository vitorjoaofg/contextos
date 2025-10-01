from __future__ import annotations

import asyncio
import logging
from typing import Iterable, List

from contextos.core.config import ProjectConfig, ServerSettings, load_project_config
from contextos.core.embeddings import EmbeddingProvider
from contextos.core.types import ContextBundle, Chunk, SearchResult, ToolDescriptor
from contextos.db.qdrant_client import QdrantStore
from contextos.mcp.protocol import (
    ContextBundleRequest,
    ContextSearchRequest,
    MCPToolCall,
    MCPToolResult,
    ProjectInfoRequest,
)

logger = logging.getLogger(__name__)


class MCPTools:
    def __init__(self, settings: ServerSettings | None = None) -> None:
        self.settings = settings or ServerSettings()
        self.project_config: ProjectConfig = load_project_config(
            self.settings.config_path
        )
        providers = self.project_config.providers
        self.embeddings = EmbeddingProvider(
            providers.embeddings.model,
            providers.embeddings.api_key_env,
        )
        self.vector_store = QdrantStore(
            url=providers.vector_store.url,
            default_collection=providers.vector_store.collection,
        )

    async def list_tools(self) -> List[ToolDescriptor]:
        default_top_k = self.project_config.retrieval.top_k
        return [
            ToolDescriptor(
                name="context.bundle",
                description="Assemble a context bundle for a given task",
                schema={
                    "type": "object",
                    "properties": {
                        "task": {"type": "string"},
                        "project_id": {"type": "string"},
                        "k_ctx": {"type": "integer", "default": default_top_k},
                        "resume": {"type": "boolean", "default": False},
                    },
                    "required": ["task"],
                },
            ),
            ToolDescriptor(
                name="context.search",
                description="Free-form semantic search across project context",
                schema={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "project_id": {"type": "string"},
                        "k": {"type": "integer", "default": default_top_k},
                    },
                    "required": ["query"],
                },
            ),
            ToolDescriptor(
                name="project.info",
                description="Project metadata and provider configuration",
                schema={
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string"},
                    },
                },
            ),
        ]

    async def project_info(self, request: ProjectInfoRequest) -> dict:
        project_id = request.project_id or self._detect_project()
        config = self.project_config
        return {
            "project": config.project.model_dump(),
            "retrieval": config.retrieval.model_dump(),
            "providers": config.providers.model_dump(),
            "selected_project": project_id,
        }

    async def context_search(self, request: ContextSearchRequest) -> List[SearchResult]:
        project_id = request.project_id or self._detect_project()
        if not await self.vector_store.collection_exists(project_id):
            raise ValueError(
                f"Project '{project_id}' not found. Run 'contextos ingest' first."
            )

        query_vector = await self._embed([request.query])
        min_score = 0.0 if self.embeddings.mock_mode() else 0.5

        points = await self.vector_store.search(
            collection=project_id,
            query_vector=query_vector[0],
            limit=request.k,
            score_threshold=min_score,
        )

        return self._convert_results(points)

    async def context_bundle(self, request: ContextBundleRequest) -> ContextBundle:
        project_id = request.project_id or self._detect_project()
        if not await self.vector_store.collection_exists(project_id):
            raise ValueError(
                f"Project '{project_id}' not found. Run 'contextos ingest' first."
            )

        embeddings = await self._embed([request.task])
        min_score = 0.0 if self.embeddings.mock_mode() else 0.5

        points = await self.vector_store.search(
            collection=project_id,
            query_vector=embeddings[0],
            limit=request.k_ctx,
            score_threshold=min_score,
        )

        results = self._convert_results(points)
        summary = self._generate_summary(results)
        todos = self._extract_todos(results) if request.resume else []

        return ContextBundle(
            project_id=project_id,
            task=request.task,
            results=results,
            summary=summary,
            todos=todos,
        )

    async def handle_call(self, call: MCPToolCall) -> MCPToolResult:
        try:
            if call.name == "context.bundle":
                request = ContextBundleRequest(**call.arguments)
                bundle = await self.context_bundle(request)
                content = [
                    {
                        "type": "resource",
                        "resource": {
                            "uri": f"contextos://bundle/{bundle.project_id}",
                            "name": f"Context Bundle: {bundle.task}",
                            "mimeType": "application/json",
                            "text": bundle.model_dump_json(indent=2),
                        },
                    }
                ]
                return MCPToolResult(content=content)

            if call.name == "context.search":
                request = ContextSearchRequest(**call.arguments)
                results = await self.context_search(request)
                formatted = self._format_search_results(results)
                return MCPToolResult(content=[{"type": "text", "text": formatted}])

            if call.name == "project.info":
                request = ProjectInfoRequest(**call.arguments)
                info = await self.project_info(request)
                return MCPToolResult(content=[{"type": "text", "text": str(info)}])

            if call.name == "project.query":
                request = ContextSearchRequest(
                    query=call.arguments.get("query", ""),
                    k=call.arguments.get("top_k", self.project_config.retrieval.top_k),
                    project_id=call.arguments.get("project_id"),
                )
                results = await self.context_search(request)
                formatted = self._format_search_results(results)
                return MCPToolResult(content=[{"type": "text", "text": formatted}])

            raise ValueError(f"Unknown tool: {call.name}")

        except Exception as exc:  # pylint: disable=broad-except
            logger.error("Tool call error: %s", exc, exc_info=True)
            return MCPToolResult(
                content=[{"type": "text", "text": f"Error: {exc}"}],
                isError=True,
            )

    async def _embed(self, texts: List[str]) -> List[List[float]]:
        return await asyncio.to_thread(self.embeddings.embed_texts, texts)

    def _detect_project(self) -> str:
        return self.project_config.providers.vector_store.collection

    def _convert_results(self, points: Iterable) -> List[SearchResult]:
        results: List[SearchResult] = []
        for point in points:
            payload = getattr(point, "payload", {}) or {}
            chunk_data = payload.get("chunk")
            if not isinstance(chunk_data, dict):
                continue
            try:
                chunk = Chunk.model_validate(chunk_data)
            except Exception as exc:  # pylint: disable=broad-except
                logger.warning("Failed to parse chunk payload: %s", exc)
                continue
            results.append(SearchResult(chunk=chunk, score=point.score))
        return results

    def _generate_summary(self, results: List[SearchResult]) -> str:
        if not results:
            return "No relevant context found"

        file_paths = [r.chunk.metadata.file_path for r in results]
        unique_files = sorted(set(file_paths))
        languages = {
            r.chunk.metadata.language for r in results if r.chunk.metadata.language
        }

        summary_parts = [
            f"Found {len(results)} relevant chunks",
            f"across {len(unique_files)} files",
        ]

        if languages:
            summary_parts.append(f"({', '.join(sorted(languages))})")

        if unique_files:
            summary_parts.append("Key files: " + ", ".join(unique_files[:3]))

        return " ".join(summary_parts)

    def _extract_todos(self, results: List[SearchResult]) -> List[str]:
        todos: List[str] = []
        for result in results:
            for line in result.chunk.content.splitlines():
                needle = line.strip()
                if "TODO" in needle or "FIXME" in needle:
                    todos.append(needle)
        return todos[:5]

    def _format_search_results(self, results: List[SearchResult]) -> str:
        if not results:
            return "No results found"

        lines: List[str] = []
        for idx, result in enumerate(results, 1):
            lines.append(
                f"{idx}. {result.chunk.metadata.file_path} (score: {result.score:.3f})"
            )
            preview = result.chunk.content.strip().splitlines()
            snippet = preview[0] if preview else ""
            lines.append(f"   {snippet[:160]}...")
            lines.append("")
        return "\n".join(lines)


__all__ = ["MCPTools"]
