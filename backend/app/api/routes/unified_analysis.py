from dataclasses import asdict

from fastapi import APIRouter, HTTPException

from app.analysis.git_diff_analyzer import GitDiffError
from app.analysis.risk_scoring import METHODOLOGY_NOTE
from app.analysis.unified_analysis import (
    analyze_repository_changes,
)
from app.api.routes.analysis import get_repository_root
from app.core import analysis_guard
from app.schemas.risk_scoring import SymbolRiskResponse
from app.schemas.unified_analysis import (
    AnalysisSummary,
    FileChangeResponse,
    UnifiedAnalysisRequest,
    UnifiedAnalysisResponse,
)

router = APIRouter(
    prefix="/repositories",
    tags=["Unified Analysis"],
)


@router.post(
    "/full-analysis",
    response_model=UnifiedAnalysisResponse,
)
def full_analysis_endpoint(
    request: UnifiedAnalysisRequest,
) -> UnifiedAnalysisResponse:

    if not (
        analysis_guard.valid_revision(
            request.base_revision
        )
        and analysis_guard.valid_revision(
            request.target_revision
        )
    ):
        raise HTTPException(
            status_code=422,
            detail="Unsupported Git revision format",
        )

    root = get_repository_root(
        request.repository
    )

    acquired = analysis_guard.ANALYSIS_SLOTS.acquire(
        blocking=False
    )

    if not acquired:
        raise HTTPException(
            status_code=429,
            detail=(
                "Analysis capacity reached. "
                "Please retry later."
            ),
            headers={"Retry-After": "2"},
        )

    try:
        try:
            report = analyze_repository_changes(
                root,
                request.base_revision,
                request.target_revision,
            )

        except (GitDiffError, ValueError) as exc:
            raise HTTPException(
                status_code=422,
                detail=(
                    "Unable to analyze the selected "
                    "Git revisions or repository"
                ),
            ) from exc

        except OSError as exc:
            raise HTTPException(
                status_code=500,
                detail="Repository analysis failed",
            ) from exc

    finally:
        analysis_guard.ANALYSIS_SLOTS.release()

    risk = report.risk_report

    return UnifiedAnalysisResponse(
        repository=request.repository,
        base_commit=risk.base_commit,
        target_commit=risk.target_commit,
        summary=AnalysisSummary(
            changed_file_count=len(report.file_changes),
            changed_python_file_count=(
                report.changed_python_file_count
            ),
            changed_symbol_count=risk.changed_symbol_count,
            scored_count=risk.scored_count,
            unknown_count=risk.unknown_count,
            highest_level=risk.highest_level,
        ),
        files=[
            FileChangeResponse(**asdict(change))
            for change in report.file_changes
        ],
        symbols=[
            SymbolRiskResponse(**asdict(item))
            for item in risk.items
        ],
        methodology=METHODOLOGY_NOTE,
        notes=report.notes,
    )
