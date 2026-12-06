<div align="center">

# CodeDNA ✦

### AI-Powered Code Intelligence & Change Impact Analysis

**Understand what changed, what depends on it, and what might break.**

[![CodeDNA CI](https://github.com/monabadarni666/CodeDNA/actions/workflows/ci.yml/badge.svg)](https://github.com/monabadarni666/CodeDNA/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.13-blue)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688)
![React](https://img.shields.io/badge/Frontend-React%20%2B%20TypeScript-61DAFB)
![Docker](https://img.shields.io/badge/Local%20deployment-Docker-2496ED)

</div>

![CodeDNA dashboard — pink and black interactive sample preview](docs/screenshots/overview.png)

> **Status:** Full-stack local application with verified Git change analysis, interactive dependency graph, AI-assisted review and test drafting, Docker-based local preview, and GitHub Actions CI. **Not hosted as a public live demo.**

## Why CodeDNA?

A seemingly small code change can affect functions across multiple files. CodeDNA combines Python static analysis, Git history, graph-based impact exploration, and evidence-grounded AI to help developers review changes **before** they merge.

## Features

| Capability | What it does |
|---|---|
| **Git change analysis** | Compares two commits and identifies changed files and Python functions/methods. |
| **Dependency graph** | Visualizes candidate function call relationships and helps explore callers. |
| **Change impact** | Highlights direct and indirect callers potentially affected by changed symbols. |
| **Explainable risk scoring** | Provides heuristic risk indicators with reasons; scores are **not** defect probabilities. |
| **Public GitHub repository import** | Imports bounded public repositories for local analysis, with no repository-code execution. |
| **AI Code Review** | Produces structured, evidence-grounded review findings and test recommendations using OpenAI. |
| **AI Pytest drafts** | Suggests syntax-checked test code, assumptions and linked evidence IDs; never auto-runs generated code. |
| **Ask CodeDNA** | Answers questions about **changes between two Git revisions**, with citations to supporting code evidence. |
| **Web dashboard** | Pink-and-black React/TypeScript interface, sample preview, live analysis and interactive graph. |
| **Engineering workflow** | Automated backend/frontend tests, Ruff, npm audit checks, Docker and GitHub Actions CI. |

## Screenshots

**Live Git change analysis — example repository**

![Live analysis with changed symbols, impact counts and risk radar](docs/screenshots/live-analysis.png)

**Interactive dependency graph — example repository**

![Dependency graph of start, login and get_user](docs/screenshots/dependency-graph.png)

The screenshots show the local development interface. The live-analysis example illustrates a changed `get_user` function, candidate callers and a heuristic medium-risk indicator.

## Architecture

```mermaid
flowchart LR
    U[React + TypeScript dashboard] -->|HTTP /api/v1| A[FastAPI backend]
    A --> G[Git repository scanner and diff]
    G --> S[Python AST symbol analysis]
    S --> D[NetworkX dependency and impact graph]
    D --> R[Explainable risk scoring]
    R --> E[Bounded AI evidence context]
    E --> O[OpenAI Responses API]
    O --> F[Review / test drafts / Q&A]
    F --> A
```

**Core technologies:** Python, FastAPI, Pydantic, Python AST, Git, NetworkX, React, TypeScript, Vite, Vitest, Pytest, Ruff, Docker, Nginx, GitHub Actions and OpenAI API.

## Quick start — local Docker demo (recommended)

Prerequisite: [Docker Desktop](https://www.docker.com/products/docker-desktop/) or an equivalent installation with Docker Compose.

```bash
git clone https://github.com/monabadarni666/CodeDNA.git
cd CodeDNA
docker compose build
docker compose up -d
docker compose ps
```

Visit **http://127.0.0.1:8080** and choose **Sample** to explore the dashboard. The Compose preview binds to `127.0.0.1` and **disables external AI calls by default**, so it does not consume OpenAI API credits.

```bash
docker compose down
```

For a live local workspace analysis, provide an appropriate Git repository to CodeDNA's local workspace. The screenshot example uses `ai-review-demo`; it is a local demonstration repository, **not** a bundled public dataset.

## Developer setup

**Backend** (Python 3.13):

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Backend documentation: **http://127.0.0.1:8001/docs**

**Frontend** (in another terminal, with compatible Node.js and npm):

```bash
cd frontend
npm ci
npm run dev
```

Frontend development site: **http://127.0.0.1:5173**

Vite proxies API requests to the locally running FastAPI backend.

## Key REST endpoints

| Endpoint | Role |
|---|---|
| `GET /api/v1/health` | Service health |
| `POST /api/v1/github/import` | Public GitHub repository import |
| `POST /api/v1/repositories/full-analysis` | Combined Git, impact and risk analysis |
| `POST /api/v1/repositories/ai-context` | Evidence selection for AI operations |
| `POST /api/v1/repositories/ai-review` | AI-assisted code review |
| `POST /api/v1/repositories/ai-tests` | AI-assisted Pytest drafts |
| `POST /api/v1/repositories/ask` | Evidence-grounded Q&A on changes |

Example of a local analysis request:

```json
{
  "repository": "ai-review-demo",
  "base_revision": "HEAD~1",
  "target_revision": "HEAD"
}
```

## Test and quality checks

```bash
cd backend
source .venv/bin/activate
python -m ruff check app tests
python -m pytest -q

cd ../frontend
npm ci
npm run test
npm run build
npm audit
```

**Verified development milestone:** 348 backend tests and 11 frontend tests passed in December 2026. The GitHub Actions workflow checks backend, frontend, secrets patterns and container builds. The CI status badge above reflects the latest workflow result.

## AI privacy and safety

- AI calls are **opt-in** and require server-side `CODEDNA_AI_ENABLED=1`, a valid `OPENAI_API_KEY`, and per-request `confirm_external_processing: true`.
- The key must stay in the server environment, **never** in browser code, screenshots, commits or a `.env` file committed to Git.
- Only analyze code that you are authorized to send to an external provider. Secret masking is **best effort**, not a guarantee.
- AI-generated review findings are hypotheses, not verified bugs. Evidence links validate references, not model reasoning.
- Generated test drafts are not executed or written to the target repository automatically.
- The provided Docker preview binds locally and has AI disabled. `compose.public.yaml` / `deploy/PHASE15_GUIDE.md` are **deployment templates**, not proof of a public deployment.
- The optional public-mode middleware uses HTTP Basic authentication and an in-process request quota. This is **not a monetary spending cap or a replacement for production-grade isolation, authentication and billing limits**.

## Project limitations

- Primary static analysis targets **Python**; dynamic imports/calls and runtime behavior may be missed.
- Risk scores are heuristic prioritization signals, not calibrated defect probabilities.
- GitHub import is for public HTTPS repositories with limited history and size.
- Ask CodeDNA answers about the selected **revision difference** and supporting excerpts, not arbitrary questions across a complete codebase.
- A public HTTPS live demo has **not** been deployed as part of this project milestone.

## Demo and portfolio

See [the 2–3 minute demo walkthrough](docs/DEMO_GUIDE.md) and [resume-ready project descriptions](docs/CV_DESCRIPTION.md).

**Repository:** https://github.com/monabadarni666/CodeDNA
