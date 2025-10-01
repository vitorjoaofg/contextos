from __future__ import annotations

from pathlib import Path
from typing import List

import yaml
from pydantic import BaseModel, Field, ConfigDict
from pydantic_settings import BaseSettings


class ProjectInfo(BaseModel):
    id: str
    name: str
    tags: List[str] = Field(default_factory=list)


class ChunkingConfig(BaseModel):
    max_chunk_size: int = 1000
    overlap: int = 100


class IngestConfig(BaseModel):
    paths: List[str] = Field(default_factory=lambda: ["src/**/*", "docs/**/*"])
    exclude: List[str] = Field(
        default_factory=lambda: [
            "**/node_modules/**",
            "**/__pycache__/**",
            "**/target/**",
            "**/.git/**",
            "**/.venv/**",
        ]
    )
    chunking: ChunkingConfig = ChunkingConfig()


class RetrievalConfig(BaseModel):
    top_k: int = 10
    min_score: float = 0.7


class EmbeddingsProvider(BaseModel):
    provider: str = "openai"
    model: str = "text-embedding-3-small"
    api_key_env: str = "OPENAI_API_KEY"


class VectorStoreProvider(BaseModel):
    provider: str = "qdrant"
    url: str = "http://localhost:6334"
    collection: str


class ProvidersConfig(BaseModel):
    embeddings: EmbeddingsProvider = EmbeddingsProvider()
    vector_store: VectorStoreProvider


class ProjectConfig(BaseModel):
    version: int = 1
    project: ProjectInfo
    ingest: IngestConfig = IngestConfig()
    retrieval: RetrievalConfig = RetrievalConfig()
    providers: ProvidersConfig


class ServerSettings(BaseSettings):
    config_path: Path = Path(".contextos.yaml")

    model_config = ConfigDict(
        env_prefix="CONTEXTOS_", env_file=".env", case_sensitive=False
    )


def load_project_config(path: Path) -> ProjectConfig:
    data = yaml.safe_load(path.read_text())
    return ProjectConfig.model_validate(data)
