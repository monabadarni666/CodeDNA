"""HTTP contract for explicitly authorized external AI review."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.git_impact import GitImpactRequest


class AIReviewRequest(GitImpactRequest):
    confirm_external_processing: bool = False


class AIReviewFindingResponse(BaseModel):
    title: str
    severity: Literal["low", "medium", "high"]
    explanation: str
    evidence_ids: list[str]
    test_recommendation: str


class AIReviewResponse(BaseModel):
    repository: str
    base_commit: str
    target_commit: str
    model: str
    summary: str
    findings: list[AIReviewFindingResponse]
    overall_recommendation: str
    evidence_count: int = Field(ge=0)
    warning: str
