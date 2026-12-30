from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=3, max_length=2000)
    document_ids: list[UUID] | None = Field(default=None, min_length=1, max_length=100)
    top_k: int = Field(default=5, ge=1, le=10)


class CitationData(BaseModel):
    document_id: str
    document_title: str
    version: int
    page_or_section: str
    snippet: str
    chunk_id: str
    url: str


class AnswerData(BaseModel):
    context_ids: list[str] = Field(default_factory=list, max_length=10)
    answer: str
    citations: list[CitationData]
    mode: Literal["real", "demo"]
    used_model: str
    latency_ms: int
    insufficient_evidence: bool
    degraded: bool = False
