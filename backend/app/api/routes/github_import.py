from dataclasses import asdict

from fastapi import APIRouter, HTTPException

from app.api.routes import analysis as analysis_routes
from app.integrations.github_public import (
    GitHubImportError,
    import_public_repository,
    list_imported_commits,
)
from app.schemas.github_import import (
    GitHubCommitResponse,
    GitHubCommitsResponse,
    GitHubImportRequest,
    GitHubImportResponse,
)

router = APIRouter(prefix="/github", tags=["Public GitHub Imports"])


@router.post("/import", response_model=GitHubImportResponse)
def import_github_repository(request: GitHubImportRequest) -> GitHubImportResponse:
    try:
        result = import_public_repository(
            analysis_routes.WORKSPACES_DIR,
            request.repository_url,
        )
    except GitHubImportError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return GitHubImportResponse(
        repository=result.repository,
        source_url=result.source_url,
        reused=result.reused,
        commits=[GitHubCommitResponse(**asdict(commit)) for commit in result.commits],
    )


@router.get("/repositories/{repository}/commits", response_model=GitHubCommitsResponse)
def get_imported_commits(repository: str) -> GitHubCommitsResponse:
    root = analysis_routes.get_repository_root(repository)
    try:
        commits = list_imported_commits(root, repository)
    except GitHubImportError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return GitHubCommitsResponse(
        repository=repository,
        commits=[GitHubCommitResponse(**asdict(commit)) for commit in commits],
    )
