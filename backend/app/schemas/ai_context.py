"""Pydantic API contract for bounded, evidence-grounded AI context."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.git_impact import GitImpactRequest


class AIContextRequest(GitImpactRequest):
    pass


class CodeEvidenceResponse(BaseModel):
    evidence_id: str
    revision: Literal["base", "target"]
    commit: str
    path: str
    qualified_name: str
    role: Literal["changed", "direct_caller", "indirect_caller"]
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    snippet: str
    truncated: bool


class AISymbolContextResponse(BaseModel):
    qualified_name: str
    old_path: str | None
    new_path: str | None
    change_type: Literal["added", "modified", "deleted"]
    risk_score: int | None = Field(default=None, ge=0, le=100)
    risk_level: Literal["low", "medium", "high", "unknown"]
    direct_callers: list[str]
    indirect_callers: list[str]
    evidence_ids: list[str]


class AIContextResponse(BaseModel):
    repository: str
    base_commit: str
    target_commit: str
    changed_file_count: int
    total_changed_symbols: int
    included_symbols: int
    omitted_symbols: int
    symbols: list[AISymbolContextResponse]
    evidence: list[CodeEvidenceResponse]
    omitted_evidence: int
    context_warning: str
