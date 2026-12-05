"""Pydantic schemas for stateless, evidence-grounded Ask CodeDNA API."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.ai_review import AIReviewRequest


class AskHistoryMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=700)


class AskCodeDNARequest(AIReviewRequest):
    question: str = Field(min_length=3, max_length=700)
    history: list[AskHistoryMessage] = Field(default_factory=list, max_length=6)


class AskCodeDNACitation(BaseModel):
    evidence_id: str
    revision: str
    commit: str
    path: str
    qualified_name: str
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    snippet: str
    truncated: bool


class AskCodeDNAResponse(BaseModel):
    repository: str
    base_commit: str
    target_commit: str
    model: str
    question: str
    status: Literal["supported", "insufficient_evidence"]
    answer: str
    citations: list[AskCodeDNACitation]
    limitations: str
    suggested_questions: list[str]
    evidence_count: int = Field(ge=0)
    warning: str
