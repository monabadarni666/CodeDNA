# CodeDNA

**AI-Powered Code Intelligence & Change Impact Analysis Platform**

CodeDNA is a developer tool designed to analyze source code,
map dependencies, identify potentially impacted components,
and support safer code changes.

## Project Status

Phase 1 — Backend Foundation

Implemented:
- Modular FastAPI backend
- Versioned REST API
- Pydantic response validation
- Interactive Swagger documentation
- Automated API tests with Pytest
- Code linting with Ruff

## Planned Features

- Repository scanning
- Static code analysis
- Dependency graph generation
- Git diff analysis
- Change impact detection
- Explainable risk scoring
- Test recommendations
- AI-powered explanations
- GitHub Pull Request integration
- Interactive React dashboard

## Tech Stack

Currently implemented:
- Python
- FastAPI
- Pydantic
- Pytest
- Ruff

Planned:
- PostgreSQL
- SQLAlchemy
- Python AST and Tree-sitter
- NetworkX
- React and TypeScript
- Cytoscape.js
- Docker

## Local Setup

```bash
git clone <repository-url>
cd CodeDNA/backend

python3 -m venv .venv
source .venv/bin/activate

python -m pip install -e ".[dev]"
```

## Run Backend

```bash
python -m uvicorn app.main:app --reload --port 8001
```

API Documentation:
http://127.0.0.1:8001/docs

Health Endpoint:
http://127.0.0.1:8001/api/v1/health

## Run Tests

```bash
python -m pytest -v
python -m ruff check app tests
```

## Architecture

- `backend/app/api` — HTTP API routes
- `backend/app/core` — Application configuration
- `backend/app/schemas` — Pydantic data schemas
- `backend/tests` — Automated tests
- `frontend` — React application (planned)

## Development Roadmap

CodeDNA is being developed incrementally.
Each feature will be implemented and tested before
being marked as complete.

## Unified Change Analysis (Phase 7)

Endpoint: POST /api/v1/repositories/full-analysis

Request fields:
- repository: local repository name
- base_revision: base Git commit
- target_revision: target Git commit

Response includes:
- Changed files and Git statuses
- Changed Python functions and methods
- Direct and indirect impact candidates
- Explainable risk scores
- Summary counts and analysis limitations

Limitations:
- Static Python analysis only
- Dynamic dependencies may be missed
- Module-level changes are not individually scored
- Maximum 200 changed files per comparison
- Risk scores are not probabilities of defects

## Backend Analysis Safeguards

The unified analysis API includes:
- Git revision format validation
- Fixed commit IDs during each comparison
- Maximum two concurrent analyses per process
- HTTP 429 when analysis capacity is exhausted
- Sanitized Git error responses
- A maximum of 200 changed files per comparison

These are initial safeguards, not a complete
production security or resource isolation system.

## Public GitHub Import (Phase 9)

Import a small public GitHub repository without checking out its files.
The Git history is kept locally under the ignored workspaces directory.

Endpoints:
- POST /api/v1/github/import (repository_url)
- GET /api/v1/github/repositories/{repository}/commits
- POST /api/v1/repositories/full-analysis

How to use:
1. Import https://github.com/OWNER/REPO.
2. Select two returned commit SHA values (base older, target newer).
3. Call full-analysis with the returned local repository name and SHA values.

Restrictions:
- Public GitHub HTTPS repositories only; no credentials or private repos
- Approximate GitHub API size <= 10000 KB; downloaded clone <= 50 MiB
- Shallow history: up to 25 commits on the default branch
- Git clone uses --no-checkout and does not run repository code
- Existing imports are reused; refresh is not implemented yet
- API metadata checks use unauthenticated GitHub requests and can be rate limited
- Initial local-demo safeguard only; not ready for public deployment

## AI Context Engine (Phase 10)

POST /api/v1/repositories/ai-context

Inputs: repository, base_revision, target_revision.

Provides bounded, line-attributed evidence from immutable Git commits,
risk-ranked changed symbols, caller references and analysis limitations.

- Python-only, static-analysis-based evidence
- At most 8 changed symbols; excerpts limited to 24 lines each
- Global context excerpt budget 12,000 characters
- Best-effort masking of simple hard-coded credentials; NOT guaranteed DLP
- Input repository code is untrusted data (prompt-injection risk)
- No LLM call or external code upload in this phase
- Do not expose source context endpoints publicly without authorization

## AI Code Review (Phase 11)

`POST /api/v1/repositories/ai-review` sends bounded code evidence to OpenAI
**only** when the server is explicitly enabled, has a configured API key, and the
request sets `confirm_external_processing: true`.

Local development (do not put the key in the repository):
- Set environment variable `OPENAI_API_KEY` to your own API key.
- Set `CODEDNA_AI_ENABLED=1` to permit external AI calls.
- Optional: `CODEDNA_AI_MODEL=gpt-4.1-mini` (default model).

Example request body:

    {"repository":"demo-project", "base_revision":"HEAD~1",
     "target_revision":"HEAD", "confirm_external_processing":true}

The JSON response contains `summary`, `findings` with validated evidence IDs,
`test_recommendation`, `overall_recommendation`, and a warning. Reviews use
OpenAI Responses API Structured Outputs, with `store: false` and an output cap.

Security: Phase 10 masking is best-effort; it does not prevent all data leaks.
Only analyze code that you are allowed to share with the model provider. This
endpoint is intended for **local development only** until user authentication,
request quotas, budget controls, audit logging without source/keys, and isolation
of external repositories are implemented. AI-generated findings are hypotheses,
not verified defects. Tests mock the provider and never spend API credits.

## AI Test Draft Generation (Phase 12)

Endpoint: `POST /api/v1/repositories/ai-tests`

Example body (the repo must exist under local workspaces):

    {"repository": "ai-review-demo", "base_revision": "HEAD~1",
     "target_revision": "HEAD", "confirm_external_processing": true}

Returns up to three evidence-grounded **draft** pytest snippets, assumptions,
references to existing evidence IDs, and syntax-validation status. Drafts are
never imported, executed, or written into analyzed repositories. Syntax-valid
code is not necessarily safe, correct, or runnable without modifications.

Set `CODEDNA_AI_ENABLED=1`, `OPENAI_API_KEY` and, if necessary on your Mac,
`SSL_CERT_FILE` in the shell launching Uvicorn. A confirmed request sends
code snippets to OpenAI and may incur API charges. Unit tests use a mocked
provider and consume no API credits. The API is for local development only;
production use requires authentication, per-user quotas, stronger secret
redaction, repository isolation and cost monitoring.

## Ask CodeDNA (Phase 13)

`POST /api/v1/repositories/ask` offers stateless Q&A **about changes between two
Git revisions**, not unrestricted retrieval of an entire repository. The backend
sends bounded changed-symbol excerpts and selected callers with best-effort
secret masking. Only explicitly opted-in requests may call OpenAI.

Example request:

```json
{
  "repository": "ai-review-demo",
  "base_revision": "HEAD~1",
  "target_revision": "HEAD",
  "question": "What might break in login after get_user changed?",
  "history": [],
  "confirm_external_processing": true
}
```

A response contains `status` (`supported` or `insufficient_evidence`),
`answer`, exact evidence `citations` including Git revisions and source line
spans, `limitations`, `suggested_questions`, and a warning. Citations are
validated against source excerpts, but factual interpretation is NOT guaranteed.

For a follow-up question, send earlier Q&A messages in `history`, alternating
`user` and `assistant` roles; a maximum of 3 complete pairs is supported. The
server does not store chat transcripts. The previous messages are untrusted
client-provided data, not privileged instructions.

Launch Uvicorn from the same terminal holding `CODEDNA_AI_ENABLED=1`, a **new
non-exposed** `OPENAI_API_KEY`, and `SSL_CERT_FILE` if required on macOS.
Each actual provider request may incur API charges. Unit tests use mocked
responses and consume no API credits. This endpoint is for local development;
public deployment requires authentication, quotas, rate limiting, stronger
secret scanning, and repository-access boundaries.


## Phase 15 — Private deployment and security

- Private Docker preview at `http://127.0.0.1:8080` with AI disabled by default.
- Public server template requires Basic auth and HTTPS; AI off by default.
- CI checks Python, React, dependencies and accidental key patterns.
- **See `deploy/PHASE15_GUIDE.md` before exposing the application publicly.**
