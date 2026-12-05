from typing import Literal

from pydantic import BaseModel

from app.schemas.git_impact import GitImpactRequest
from app.schemas.risk_scoring import SymbolRiskResponse


class UnifiedAnalysisRequest(GitImpactRequest):
    pass


class FileChangeResponse(BaseModel):
    change_type: Literal[
        "added",
        "modified",
        "deleted",
        "renamed",
        "copied",
        "type_changed",
    ]
    old_path: str | None
    new_path: str | None


class AnalysisSummary(BaseModel):
    changed_file_count: int
    changed_python_file_count: int
    changed_symbol_count: int
    scored_count: int
    unknown_count: int
    highest_level: Literal[
        "none",
        "low",
        "medium",
        "high",
        "unknown",
    ]


class UnifiedAnalysisResponse(BaseModel):
    repository: str
    base_commit: str
    target_commit: str
    summary: AnalysisSummary
    files: list[FileChangeResponse]
    symbols: list[SymbolRiskResponse]
    methodology: str
    notes: list[str]
