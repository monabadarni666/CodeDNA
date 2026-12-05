# CodeDNA Phase 15: private preview and deployment safety

**Scope:** This phase adds controlled local Docker preview, a password-protected
public deployment template, a per-process AI request cap, and CI. It **does not**
create a public server or domain, and does not claim production-grade multiuser
security. CodeDNA should remain a **private portfolio demo** unless independently
security-reviewed and tested on an actual hosting environment.

## New safety controls

- Local development (`CODEDNA_PUBLIC_MODE=0`) continues unchanged.
- Public deployment (`CODEDNA_PUBLIC_MODE=1`) fails closed without a user and a
  secret password of at least 16 characters. All API routes (including docs)
  require HTTP Basic auth. Do not deploy on HTTP: password authentication must
  only be used behind HTTPS.
- In public mode, paid AI requests are blocked unless
  `CODEDNA_PUBLIC_AI_ENABLED=1`; normal `CODEDNA_AI_ENABLED=1` is also required.
- If enabled, each **single** backend process limits AI requests across review,
  test generation and Ask CodeDNA to a configurable count per hour (default 5).
  **Not a billing limit!** It resets on process restart and is not safe for
  multi-instance deployment. Configure a strict API project budget/usage limits
  in the provider dashboard before enabling AI. Avoid exposing real private
  code or allowing untrusted strangers to authenticate.
- The React public login stores credentials only in JS memory (no
  localStorage). Reloading the page requires signing in again. This is a
  simple **single-user** portfolio gate, not a full authentication product.
- API bodies over 1 MiB with Content-Length are rejected; Nginx also enforces
  1 MiB on proxied requests. The app does not independently stream-limit
  chunked HTTP: don't bypass the proxy in public mode.
- Repository imports and code processing are not fully sandboxed. This is
  particularly important for arbitrary third-party repositories and future
  AI features. Do not run generated tests automatically.

## Local Docker preview (does not spend OpenAI credits)

Install Docker Desktop, then in the CodeDNA project root run:

```sh
docker compose build
docker compose up -d
```

Open `http://127.0.0.1:8080`. The only published preview port is bound to
`127.0.0.1`, not the public network. The backend service is accessible only
inside the Compose network. AI is OFF. Imported repos are stored in the
named volume `codedna_workspaces` and survive container restarts. Don't upload
untrusted/private code to a public portfolio demo.

Stop with `docker compose down` (do NOT use `-v` unless you intend to delete
workspace data).

## Optional deployment with your own domain and hosting

1. Choose a trusted VPS/hosting provider and a domain, configure DNS A/AAAA
   records and firewall ports 80/443. Ensure no other reverse proxy is exposed.
2. Copy `deploy/public.env.template` to **repository-root** `.env` and fill
   `CODEDNA_DOMAIN`, a username, and a unique long password. `.env` is
   excluded by Git. Never paste it into chat or commit it.
3. Keep `CODEDNA_AI_ENABLED=0` and `CODEDNA_PUBLIC_AI_ENABLED=0` initially.
   If a key was ever shared, revoke it and use a new project-scoped API key.
4. Run from the project root:

```sh
docker compose -f compose.yaml -f compose.public.yaml build
docker compose -f compose.yaml -f compose.public.yaml up -d
```

5. Visit `https://YOUR_DOMAIN`. The public build shows the CodeDNA login.
   Caddy requests TLS certificates automatically if your DNS and ports work.
   Confirm wrong credentials get HTTP 401 and correct ones allow analysis.
6. Test the entire app: import, revisions, graph, review (AI remains disabled),
   security headers, HTTPS and logs. Keep AI OFF for publicly shared demos.

**Important:** `docker compose config` may expose secrets in its output; do
not paste full Compose or `.env` output online. Docker environment variables
are not encrypted at rest and can be read by server administrators. For
stronger deployments use managed secrets and a real login provider.

## CI

`.github/workflows/ci.yml` runs Ruff and Pytest, Frontend Vitest/build,
`npm audit --audit-level=high`, and a minimal Git-tracked secret pattern
check on push and pull requests. The pattern check is not a full secret
scanner. Do not confuse a green CI check with an audited security posture.

## Decisions / limitations

- Static Python analysis is not a proof of runtime behavior.
- AI findings may be inaccurate; cited evidence should be reviewed manually.
- AI-generated tests are **drafts**, never executed automatically.
- Per-process counters are not resilient, distributed quotas or spending caps.
- Public login lacks SSO, user management, CSRF protection for cookie sessions
  (no cookies are used), brute-force lockout and detailed access audit. Add
  an identity provider and rate-limiting reverse proxy before a broader launch.
- Use separate credentials for CodeDNA and OpenAI. The OpenAI key must remain
  server-side and must never be bundled in the Vite frontend.
