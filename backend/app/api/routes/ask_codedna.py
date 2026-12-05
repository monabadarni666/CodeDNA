"""Stateless Ask CodeDNA with explicit external-processing consent."""

from dataclasses import asdict

from fastapi import APIRouter, HTTPException

from app.analysis.ai_context import build_ai_context
from app.analysis.ai_review import (
    AIConfigError,
    AIContextError,
    AIProviderError,
    get_ai_configuration,
)
from app.analysis.ask_codedna import ChatHistoryTurn, ask_codedna
from app.analysis.git_diff_analyzer import GitDiffError
from app.api.routes.analysis import get_repository_root
from app.core import analysis_guard
from app.schemas.ask_codedna import (
    AskCodeDNACitation,
    AskCodeDNARequest,
    AskCodeDNAResponse,
)

router = APIRouter(prefix="/repositories", tags=["Ask CodeDNA"])


@router.post("/ask", response_model=AskCodeDNAResponse)
def ask_codedna_endpoint(request: AskCodeDNARequest) -> AskCodeDNAResponse:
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
            context = build_ai_context(root, request.base_revision, request.target_revision)
            answer = ask_codedna(
                context,
                request.question,
                [ChatHistoryTurn(role=t.role, content=t.content) for t in request.history],
            )
        except (GitDiffError, ValueError, AIContextError) as exc:
            raise HTTPException(
                status_code=422, detail="Unable to answer from the selected code changes"
            ) from exc
        except AIConfigError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except AIProviderError as exc:
            raise HTTPException(
                status_code=502, detail=f"External Ask CodeDNA request failed: {exc}"
            ) from exc
        except OSError as exc:
            raise HTTPException(
                status_code=500, detail="Ask CodeDNA processing failed"
            ) from exc
    finally:
        analysis_guard.ANALYSIS_SLOTS.release()

    return AskCodeDNAResponse(
        repository=request.repository,
        base_commit=answer.base_commit,
        target_commit=answer.target_commit,
        model=answer.model,
        question=answer.question,
        status=answer.status,
        answer=answer.answer,
        citations=[AskCodeDNACitation(**asdict(c)) for c in answer.citations],
        limitations=answer.limitations,
        suggested_questions=answer.suggested_questions,
        evidence_count=answer.evidence_count,
        warning=answer.warning,
    )
