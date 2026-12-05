"""No external AI calls or secrets; tests public protection on a fake API."""

import base64

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.deployment_security import (
    DeploymentSecurityMiddleware,
    deployment_settings,
)


def sample_app():
    app = FastAPI()
    app.add_middleware(DeploymentSecurityMiddleware)

    @app.get("/api/v1/health")
    def health():
        return {"ok": True}

    @app.post("/api/v1/repositories/ask")
    def ask():
        return {"ok": True}

    return app


def header(user="developer", password="super-long-secret-password"):
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


def public_env(monkeypatch, *, ai="0", limit="5"):
    monkeypatch.setenv("CODEDNA_PUBLIC_MODE", "1")
    monkeypatch.setenv("CODEDNA_ACCESS_USER", "developer")
    monkeypatch.setenv("CODEDNA_ACCESS_PASSWORD", "super-long-secret-password")
    monkeypatch.setenv("CODEDNA_PUBLIC_AI_ENABLED", ai)
    monkeypatch.setenv("CODEDNA_PUBLIC_AI_REQUESTS_PER_HOUR", limit)


def test_local_mode_requires_no_auth(monkeypatch):
    monkeypatch.setenv("CODEDNA_PUBLIC_MODE", "0")
    with TestClient(sample_app()) as client:
        assert client.get("/api/v1/health").status_code == 200


def test_public_mode_requires_auth_for_everything(monkeypatch):
    public_env(monkeypatch)
    with TestClient(sample_app()) as client:
        response = client.get("/api/v1/health")
        assert response.status_code == 401
        assert response.headers["www-authenticate"].startswith("Basic")
        assert client.get("/api/v1/health", headers=header(password="wrong")).status_code == 401
        assert client.get("/api/v1/health", headers=header()).status_code == 200
        assert client.get("/docs").status_code == 401


def test_missing_password_fails_closed(monkeypatch):
    public_env(monkeypatch)
    monkeypatch.delenv("CODEDNA_ACCESS_PASSWORD", raising=False)
    with pytest.raises(RuntimeError, match=r"16\+"):
        deployment_settings()


def test_ai_disabled_by_default(monkeypatch):
    public_env(monkeypatch)
    with TestClient(sample_app()) as client:
        assert client.post("/api/v1/repositories/ask", headers=header()).status_code == 403


def test_ai_hourly_limit(monkeypatch):
    public_env(monkeypatch, ai="1", limit="2")
    with TestClient(sample_app()) as client:
        assert client.post("/api/v1/repositories/ask", headers=header()).status_code == 200
        assert client.post("/api/v1/repositories/ask", headers=header()).status_code == 200
        assert client.post("/api/v1/repositories/ask", headers=header()).status_code == 429


def test_reject_oversized_payload(monkeypatch):
    public_env(monkeypatch)
    with TestClient(sample_app()) as client:
        assert client.post("/not-found", headers=header(), content=b"a" * 1_048_577).status_code == 413


def test_invalid_public_config(monkeypatch):
    public_env(monkeypatch, limit="0")
    with pytest.raises(RuntimeError, match="1..60"):
        deployment_settings()
