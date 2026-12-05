from fastapi import FastAPI

from app.api.routes.ai_context import router as ai_context_router
from app.api.routes.ai_review import router as ai_review_router
from app.api.routes.ai_tests import router as ai_tests_router
from app.api.routes.analysis import router as analysis_router
from app.api.routes.ask_codedna import router as ask_codedna_router
from app.api.routes.git_impact import router as git_impact_router
from app.api.routes.github_import import router as github_import_router
from app.api.routes.graphs import router as graphs_router
from app.api.routes.health import router as health_router
from app.api.routes.repositories import (
    router as repositories_router,
)
from app.api.routes.repository_graphs import router as repository_graphs_router
from app.api.routes.risk_scoring import router as risk_scoring_router
from app.api.routes.unified_analysis import router as unified_analysis_router
from app.core.config import (
    APP_DESCRIPTION,
    APP_NAME,
    APP_VERSION,
)
from app.core.deployment_security import DeploymentSecurityMiddleware

app = FastAPI(
    title=APP_NAME,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
)

app.include_router(
    health_router,
    prefix="/api/v1",
)

app.include_router(
    repositories_router,
    prefix="/api/v1",
)

app.include_router(
    analysis_router,
    prefix="/api/v1",
)

app.include_router(
    graphs_router,
    prefix="/api/v1",
)

app.include_router(
    repository_graphs_router,
    prefix="/api/v1",
)


app.include_router(
    git_impact_router,
    prefix="/api/v1",
)

app.include_router(
    risk_scoring_router,
    prefix="/api/v1",
)

app.include_router(
    unified_analysis_router,
    prefix="/api/v1",
)

app.include_router(
    github_import_router,
    prefix="/api/v1",
)

app.include_router(
    ai_context_router,
    prefix="/api/v1",
)

app.include_router(
    ai_review_router,
    prefix="/api/v1",
)

app.include_router(
    ai_tests_router,
    prefix="/api/v1",
)

app.include_router(
    ask_codedna_router,
    prefix="/api/v1",
)

@app.get("/", tags=["General"])
def root() -> dict[str, str]:
    return {
        "message": "Welcome to CodeDNA API",
        "version": APP_VERSION,
    }


# Phase 15: public mode fails closed without strong credentials.
app.add_middleware(DeploymentSecurityMiddleware)
