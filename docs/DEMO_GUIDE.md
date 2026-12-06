# CodeDNA — Interview Demo (2–3 minutes)

## Setup

Launch Docker Desktop, then run `docker compose up -d --build` from the repository root. Visit `http://127.0.0.1:8080`.

The local Docker deployment intentionally disables OpenAI calls. Use **Sample** for an offline visual tour. A live AI demo requires a separately configured development backend, valid credentials, and explicit permission to send code to OpenAI. Never disclose an API key during screen sharing.

## Walkthrough

1. **Overview (20 seconds).** "CodeDNA makes the impact of a code change understandable. It maps Python call relationships, compares Git revisions, and helps prioritize risk."
2. **Git comparison (35 seconds).** Demonstrate the verified local `ai-review-demo` repository using `HEAD~1` versus `HEAD` in Live mode **only if a suitable local repository is available**. Explain the changed `get_user` return keys (`active` to `status`).
3. **Graph (35 seconds).** Point out `start`, `login`, and `get_user`. Explain how callers can be affected even when their source code was unchanged.
4. **Risk (25 seconds).** Explain that "medium" is a **heuristic risk signal** and why the changed contract deserves review.
5. **AI features (35 seconds).** Describe evidence-grounded AI Code Review, Pytest test drafts and Ask CodeDNA. Show validated screenshots/output only when configured; do not make a billable call just for the interview.
6. **Engineering (20 seconds).** Mention FastAPI/Pydantic, React/TypeScript, Docker, Ruff, Pytest/Vitest and GitHub Actions, backed by passing CI.

## A useful 20-second pitch

"I built CodeDNA, a full-stack developer tool that connects Git diff analysis with Python static-analysis graphs. It identifies changed symbols and potential downstream callers, assigns explainable risk indicators, and uses OpenAI to suggest evidence-linked reviews and test drafts. I added a React dashboard, Docker, and CI to make the prototype reproducible."

## Boundaries to state clearly

- The demo runs locally; there is no hosted public website yet.
- The Python graph is static; unknown dynamic calls are not guaranteed to be discovered.
- Generated test drafts are syntax checked, not automatically executed or proven correct.
- AI features involve an external API and need consent, access protection and cost controls.
