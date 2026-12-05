"""Opt-in AI review endpoint; never executes analyzed repository code."""

from dataclasses import asdict

from fastapi import APIRouter, HTTPException

from app.analysis.ai_context import build_ai_context
from app.analysis.ai_review import (
    AIConfigError,
    AIContextError,
    AIProviderError,
    get_ai_configuration,
    run_ai_review,
)
from app.analysis.git_diff_analyzer import GitDiffError
from app.api.routes.analysis import get_repository_root
from app.core import analysis_guard
from app.schemas.ai_review import (
    AIReviewFindingResponse,
    AIReviewRequest,
    AIReviewResponse,
)

router = APIRouter(prefix="/repositories", tags=["AI Code Review"])


@router.post("/ai-review", response_model=AIReviewResponse)
def ai_review_endpoint(request: AIReviewRequest) -> AIReviewResponse:
    if not request.confirm_external_processing:
        raise HTTPException(
            status_code=422,
            detail="Explicit consent to send code evidence to an external AI provider is required",
        )
    if not (
        analysis_guard.valid_revision(request.base_revision)
        and analysis_guard.valid_revision(request.target_revision)
    ):
        raise HTTPException(status_code=422, detail="Unsupported Git revision format")
    try:
        get_ai_configuration()
    except AIConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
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
            context = build_ai_context(
                root, request.base_revision, request.target_revision
            )
            review = run_ai_review(context)
        except (GitDiffError, ValueError, AIContextError) as exc:
            raise HTTPException(
                status_code=422, detail="Unable to review the selected code changes"
            ) from exc
        except AIProviderError as exc:
            # Every AIProviderError is a fixed internal diagnostic, not the
            # provider's raw response, source text, or secret credentials.
            raise HTTPException(
                status_code=502, detail=f"External AI review failed: {exc}"
            ) from exc
        except OSError as exc:
            raise HTTPException(status_code=500, detail="AI review processing failed") from exc
    finally:
        analysis_guard.ANALYSIS_SLOTS.release()
    return AIReviewResponse(
        repository=request.repository,
        base_commit=review.base_commit,
        target_commit=review.target_commit,
        model=review.model,
        summary=review.summary,
        findings=[AIReviewFindingResponse(**asdict(item)) for item in review.findings],
        overall_recommendation=review.overall_recommendation,
        evidence_count=review.evidence_count,
        warning=review.warning,
    )
