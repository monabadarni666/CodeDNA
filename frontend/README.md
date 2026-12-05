# CodeDNA Frontend — Phase 14

Responsive dark rose/pink + black + subtle glitter React/TypeScript UI for the CodeDNA FastAPI backend.

## Start locally

Prerequisites: Node.js 22.12+ (or 20.19+), npm, Python backend with Phase 13 installed.

Terminal 1:

```bash
cd ~/Projects/CodeDNA/backend
source .venv/bin/activate
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Terminal 2:

```bash
cd ~/Projects/CodeDNA/frontend
npm install
npm run test
npm run build
npm run dev
```

Open http://127.0.0.1:5173. Vite proxies `/api` to http://127.0.0.1:8001; no CORS/backend changes are needed for local development.

**Sample mode** is clearly labelled and uses synthetic, illustrative results. To analyze real code, click **Live**, choose a workspace repository or import a *public* GitHub repo, choose two Git revisions, then click **Analyze changes**. The **Review**, **Test generation**, and **Ask** tabs require explicit consent for each UI session; their buttons send evidence-grounded code snippets to the OpenAI API only after consent is checked. The browser never receives or stores the OpenAI API key. The key must exist **only on the backend terminal** (`OPENAI_API_KEY`, `CODEDNA_AI_ENABLED=1`, verified SSL CA setting).

## Included

- Local workspace repo selection, public GitHub import and Git revision selection
- Unified change analysis dashboard and heuristic risk radar
- Interactive, zoomable candidate dependency graph, code symbol listing
- AI Code Review, syntax-checked **unexecuted** Pytest drafts, evidence-grounded Ask CodeDNA
- Backend availability indicator, errors, loading states, report export, responsive layout and reduced-motion support
- React+TypeScript+Vite, Vitest tests

## Important limitations

- The graph displays the first 48 nodes to keep the SVG responsive. It is an overview, not a graph-theoretic proof. Call links are candidates.
- AI-generated findings and test drafts are not verified for correctness. Generated Python **is never executed in the frontend**.
- Frontend-only; this release does **not** deploy the app or make it safe to expose publicly. Public hosting, authentication, rate limiting, centralized configuration, spending controls, security validation and CI/CD belong in Phase 15.
- No API key belongs in Vite `.env`, frontend source code or Git.
- The separate uncommitted backend `app/analysis/git_change_impact.py` is deliberately untouched by the installer.
- Local server may reject URL after a git update until Uvicorn restarts. Repo folder must be under backend's configured workspaces.
