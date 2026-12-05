"""Evidence-only endpoint; does not call an LLM provider."""

from dataclasses import asdict

from fastapi import APIRouter, HTTPException

from app.analysis.ai_context import build_ai_context
from app.analysis.git_diff_analyzer import GitDiffError
from app.api.routes.analysis import get_repository_root
from app.core import analysis_guard
from app.schemas.ai_context import (
    AIContextRequest,
    AIContextResponse,
    AISymbolContextResponse,
    CodeEvidenceResponse,
)

router = APIRouter(prefix="/repositories", tags=["AI Context"])


@router.post("/ai-context", response_model=AIContextResponse)
def ai_context_endpoint(request: AIContextRequest) -> AIContextResponse:
    if not (
        analysis_guard.valid_revision(request.base_revision)
        and analysis_guard.valid_revision(request.target_revision)
    ):
        raise HTTPException(status_code=422, detail="Unsupported Git revision format")

    root = get_repository_root(request.repository)
    acquired = analysis_guard.ANALYSIS_SLOTS.acquire(blocking=False)
    if not acquired:
        raise HTTPException(
            status_code=429,
            detail="Analysis capacity reached. Please retry later.",
            headers={"Retry-After": "2"},
        )

    try:
        try:
            report = build_ai_context(root, request.base_revision, request.target_revision)
        except (GitDiffError, ValueError) as exc:
            raise HTTPException(
                status_code=422,
                detail="Unable to build context for selected revisions",
            ) from exc
        except OSError as exc:
            raise HTTPException(status_code=500, detail="AI context generation failed") from exc
    finally:
        analysis_guard.ANALYSIS_SLOTS.release()

    return AIContextResponse(
        repository=request.repository,
        base_commit=report.base_commit,
        target_commit=report.target_commit,
        changed_file_count=report.changed_file_count,
        total_changed_symbols=report.total_changed_symbols,
        included_symbols=report.included_symbols,
        omitted_symbols=report.omitted_symbols,
        symbols=[AISymbolContextResponse(**asdict(item)) for item in report.symbols],
        evidence=[CodeEvidenceResponse(**asdict(item)) for item in report.evidence],
        omitted_evidence=report.omitted_evidence,
        context_warning=report.context_warning,
    )
