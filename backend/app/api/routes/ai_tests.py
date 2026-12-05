"""Explicitly opted-in external AI test drafts; no execution or disk writes."""

from dataclasses import asdict

from fastapi import APIRouter, HTTPException

from app.analysis.ai_context import build_ai_context
from app.analysis.ai_review import (
    AIConfigError,
    AIContextError,
    AIProviderError,
    get_ai_configuration,
)
from app.analysis.ai_test_generation import generate_pytest_drafts
from app.analysis.git_diff_analyzer import GitDiffError
from app.api.routes.analysis import get_repository_root
from app.core import analysis_guard
from app.schemas.ai_tests import (
    AITestDraftRequest,
    AITestDraftResponse,
    PytestDraftResponse,
)

router = APIRouter(prefix="/repositories", tags=["AI Test Drafts"])


@router.post("/ai-tests", response_model=AITestDraftResponse)
def ai_tests_endpoint(request: AITestDraftRequest) -> AITestDraftResponse:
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
            result = generate_pytest_drafts(context)
        except (GitDiffError, ValueError, AIContextError) as exc:
            raise HTTPException(
                status_code=422, detail="Unable to generate tests for selected changes"
            ) from exc
        except AIConfigError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except AIProviderError as exc:
            # Provider exception strings contain only fixed, redacted diagnostics.
            raise HTTPException(
                status_code=502, detail=f"External AI test generation failed: {exc}"
            ) from exc
        except OSError as exc:
            raise HTTPException(
                status_code=500, detail="Test draft processing failed"
            ) from exc
    finally:
        analysis_guard.ANALYSIS_SLOTS.release()

    return AITestDraftResponse(
        repository=request.repository,
        base_commit=result.base_commit,
        target_commit=result.target_commit,
        model=result.model,
        summary=result.summary,
        drafts=[PytestDraftResponse(**asdict(d)) for d in result.drafts],
        evidence_count=result.evidence_count,
        warning=result.warning,
    )
