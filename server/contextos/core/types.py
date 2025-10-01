from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field, ConfigDict


class ChunkMetadata(BaseModel):
    file_path: str
    chunk_type: str
    language: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    created_at: int
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    file_hash: str


class Chunk(BaseModel):
    id: str
    project_id: str
    content: str
    metadata: ChunkMetadata


class SearchResult(BaseModel):
    chunk: Chunk
    score: float


class ToolDescriptor(BaseModel):
    name: str
    description: str
    schema_: dict = Field(
        default_factory=dict, alias="schema", serialization_alias="schema"
    )

    model_config = ConfigDict(populate_by_name=True)


class ContextBundle(BaseModel):
    project_id: str
    task: str
    results: List[SearchResult]
    summary: Optional[str] = None
    todos: List[str] = Field(default_factory=list)


class ContextResource(BaseModel):
    title: str
    text: str
    metadata: ChunkMetadata


class BundleItem(BaseModel):
    type: str = Field(default="text")
    resource: ContextResource


class BundleResponse(BaseModel):
    content: List[BundleItem]
