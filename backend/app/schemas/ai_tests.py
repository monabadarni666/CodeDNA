"""HTTP schemas for evidence-grounded, non-executed pytest draft suggestions."""

from pydantic import BaseModel, Field

from app.schemas.ai_review import AIReviewRequest


class AITestDraftRequest(AIReviewRequest):
    pass


class PytestDraftResponse(BaseModel):
    title: str
    rationale: str
    evidence_ids: list[str]
    pytest_code: str
    assumptions: str
    syntax_valid: bool


class AITestDraftResponse(BaseModel):
    repository: str
    base_commit: str
    target_commit: str
    model: str
    summary: str
    drafts: list[PytestDraftResponse]
    evidence_count: int = Field(ge=0)
    warning: str
