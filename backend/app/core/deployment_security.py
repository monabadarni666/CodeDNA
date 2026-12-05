"""Fail-closed deployment access control for CodeDNA's optional public server.

Local development is unchanged. Public mode is authenticated on *all* endpoints,
not merely on the billable AI endpoints. There is also a small, per-process AI
request quota; this is a safety layer, NOT a monetary spending cap.
"""

import base64
import binascii
import hmac
import os
import threading
import time
from collections import deque

from starlette.responses import PlainTextResponse

AI_PATHS = frozenset(
    {
        "/api/v1/repositories/ai-review",
        "/api/v1/repositories/ai-tests",
        "/api/v1/repositories/ask",
    }
)


def deployment_settings() -> tuple[bool, str, str, bool, int]:
    mode = os.getenv("CODEDNA_PUBLIC_MODE", "0")
    if mode not in ("0", "1"):
        raise RuntimeError("CODEDNA_PUBLIC_MODE must be 0 or 1")
    if mode == "0":
        return False, "", "", False, 0

    username = os.getenv("CODEDNA_ACCESS_USER", "")
    password = os.getenv("CODEDNA_ACCESS_PASSWORD", "")
    if len(username) < 3 or ":" in username or len(password) < 16:
        raise RuntimeError("Public mode requires an access user and a 16+ character password")
    public_ai = os.getenv("CODEDNA_PUBLIC_AI_ENABLED", "0")
    if public_ai not in ("0", "1"):
        raise RuntimeError("CODEDNA_PUBLIC_AI_ENABLED must be 0 or 1")
    limit_text = os.getenv("CODEDNA_PUBLIC_AI_REQUESTS_PER_HOUR", "5")
    try:
        limit = int(limit_text)
    except ValueError as exc:
        raise RuntimeError("Invalid public AI request limit") from exc
    if not 1 <= limit <= 60:
        raise RuntimeError("Public AI request limit must be 1..60")
    return True, username, password, public_ai == "1", limit


def _authorized(header: bytes | None, username: str, password: str) -> bool:
    if not header or len(header) > 2048 or not header.lower().startswith(b"basic "):
        return False
    try:
        decoded = base64.b64decode(header[6:], validate=True).decode("utf-8")
        candidate_user, candidate_password = decoded.split(":", 1)
    except (ValueError, UnicodeDecodeError, binascii.Error):
        return False
    user_ok = hmac.compare_digest(candidate_user.encode(), username.encode())
    password_ok = hmac.compare_digest(candidate_password.encode(), password.encode())
    return user_ok and password_ok


class DeploymentSecurityMiddleware:
    def __init__(self, app):
        self.app = app
        self.public, self.user, self.password, self.ai_allowed, self.ai_limit = deployment_settings()
        self._requests: deque[float] = deque()
        self._lock = threading.Lock()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not self.public:
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        if not _authorized(headers.get(b"authorization"), self.user, self.password):
            response = PlainTextResponse(
                "Authentication required",
                status_code=401,
                headers={
                    "WWW-Authenticate": 'Basic realm="CodeDNA Private API"',
                    "Cache-Control": "no-store",
                },
            )
            await response(scope, receive, send)
            return

        try:
            size = int(headers.get(b"content-length", b"0"))
        except ValueError:
            size = -1
        if size < 0 or size > 1_048_576:
            await PlainTextResponse("Request too large", status_code=413)(scope, receive, send)
            return

        if scope["method"] == "POST" and scope["path"] in AI_PATHS:
            if not self.ai_allowed:
                await PlainTextResponse("Public AI requests are disabled", status_code=403)(
                    scope, receive, send
                )
                return
            now = time.monotonic()
            with self._lock:
                while self._requests and now - self._requests[0] >= 3600:
                    self._requests.popleft()
                allowed = len(self._requests) < self.ai_limit
                if allowed:
                    self._requests.append(now)
            if not allowed:
                await PlainTextResponse(
                    "Public AI request limit reached",
                    status_code=429,
                    headers={"Retry-After": "3600", "Cache-Control": "no-store"},
                )(scope, receive, send)
                return
        await self.app(scope, receive, send)
