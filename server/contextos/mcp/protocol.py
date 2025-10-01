from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ContextBundleRequest(BaseModel):
    task: str
    project_id: Optional[str] = None
    k_ctx: int = 12
    resume: bool = False


class ContextSearchRequest(BaseModel):
    query: str
    k: int = 20
    project_id: Optional[str] = None


class ProjectInfoRequest(BaseModel):
    project_id: Optional[str] = None


class MCPToolCall(BaseModel):
    name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)


class MCPToolResult(BaseModel):
    content: List[Dict[str, Any]]
    isError: bool = False
