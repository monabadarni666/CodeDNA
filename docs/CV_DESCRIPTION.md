# CodeDNA — CV / LinkedIn text (English)

## One-page ATS CV — recommended compact entry

**CodeDNA | AI-Powered Code Intelligence Platform** — [GitHub](https://github.com/monabadarni666/CodeDNA)

**Python, FastAPI, React, TypeScript, NetworkX, OpenAI API, Docker, GitHub Actions**

- Built a full-stack developer tool that analyzes Git revisions, maps Python function dependencies, and highlights downstream change-impact risks.
- Integrated evidence-grounded AI code review, Pytest test drafts, and contextual Q&A; developed a React dashboard with an interactive dependency graph.
- Added Docker deployment and GitHub Actions CI; validated **348 backend and 11 frontend tests**.

## Extra-short version (when CV space is tight)

**CodeDNA — Full-Stack AI Developer Tool** | [GitHub](https://github.com/monabadarni666/CodeDNA)

Built a FastAPI + React platform for Git change-impact analysis, interactive dependency graphs, explainable risk scoring, and evidence-grounded OpenAI reviews/test drafts. Dockerized with GitHub Actions CI.

## LinkedIn project description

CodeDNA is a full-stack code intelligence platform I built to help developers understand the impact of changes across Python projects. It analyzes Git revisions and AST-derived dependencies, visualizes candidate callers, and provides explainable risk indicators. AI-assisted features generate evidence-grounded code review findings, Pytest test drafts, and answers to questions about the selected code changes. The application uses FastAPI, React, TypeScript, NetworkX, Docker, and GitHub Actions. It has been verified locally and is open source on GitHub; a public hosted demo is not yet available.

## Interview talking points

- Design: static AST analysis -> dependency graph -> changed-symbol impact -> risk scoring -> bounded AI evidence.
- Robustness: structured outputs, evidence-ID validation, test draft syntax checks, API error handling.
- Security: explicit external-processing consent, key kept server-side, Docker local default AI disabled.
- Limitation: dynamic Python calls may be missed; scores are heuristic and AI results need review.
