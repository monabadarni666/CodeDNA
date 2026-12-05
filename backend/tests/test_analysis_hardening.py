import subprocess
from pathlib import Path
from threading import BoundedSemaphore

import pytest
from fastapi.testclient import TestClient

from app.analysis import unified_analysis
from app.api.routes import analysis as analysis_routes
from app.core import analysis_guard
from app.main import app

client = TestClient(app)

URL = "/api/v1/repositories/full-analysis"


@pytest.mark.parametrize(
    "revision",
    [
        "HEAD",
        "HEAD~1",
        "HEAD^2",
        "main",
        "feature/login",
        "refs/tags/v1.2.0",
        "a" * 40,
    ],
)
def test_valid_git_revisions(revision: str) -> None:
    assert analysis_guard.valid_revision(revision)


@pytest.mark.parametrize(
    "revision",
    [
        "",
        "-bad",
        "HEAD@{1}",
        "HEAD:README.md",
        "a..b",
        "feature//bug",
        "HEAD~1000",
        "with space",
        "foo\nbar",
        "x/",
    ],
)
def test_invalid_git_revisions(revision: str) -> None:
    assert not analysis_guard.valid_revision(revision)


@pytest.fixture
def empty_workspace(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Path:
    workspace = tmp_path / "workspaces"
    repository = workspace / "demo-project"

    repository.mkdir(parents=True)

    monkeypatch.setattr(
        analysis_routes,
        "WORKSPACES_DIR",
        workspace,
    )

    return repository


def request_analysis(
    base: str = "HEAD",
    target: str = "HEAD",
):
    return client.post(
        URL,
        json={
            "repository": "demo-project",
            "base_revision": base,
            "target_revision": target,
        },
    )


def test_invalid_revision_returns_422(
    empty_workspace: Path,
) -> None:
    response = request_analysis(
        "HEAD@{1}",
        "HEAD",
    )

    assert response.status_code == 422
    assert (
        response.json()["detail"]
        == "Unsupported Git revision format"
    )


def test_server_busy_returns_429(
    empty_workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    semaphore = BoundedSemaphore(1)

    monkeypatch.setattr(
        analysis_guard,
        "ANALYSIS_SLOTS",
        semaphore,
    )

    assert semaphore.acquire(blocking=False)

    try:
        response = request_analysis()

        assert response.status_code == 429
        assert response.headers["retry-after"] == "2"

    finally:
        semaphore.release()


def test_slot_released_after_analysis_error(
    empty_workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    semaphore = BoundedSemaphore(1)

    monkeypatch.setattr(
        analysis_guard,
        "ANALYSIS_SLOTS",
        semaphore,
    )

    # The directory exists but is not a Git repository.
    response = request_analysis()

    assert response.status_code == 422

    # Internal Git stderr must not be exposed.
    detail = response.json()["detail"]

    assert "Git command failed" not in detail
    assert str(empty_workspace) not in detail

    # A failed analysis must release its slot.
    assert semaphore.acquire(blocking=False)
    semaphore.release()


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
        timeout=15,
    )

    return result.stdout.strip()


def test_commit_revisions_are_frozen(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "repository"
    root.mkdir()

    git(root, "init", "-q")
    git(root, "config", "user.name", "CodeDNA Test")
    git(
        root,
        "config",
        "user.email",
        "codedna@example.test",
    )

    file_path = root / "main.py"

    file_path.write_text(
        "def main():\n    return 1\n",
        encoding="utf-8",
    )

    git(root, "add", "-A")
    git(root, "commit", "-qm", "base")

    base = git(root, "rev-parse", "HEAD")

    file_path.write_text(
        "def main():\n    return 2\n",
        encoding="utf-8",
    )

    git(root, "add", "-A")
    git(root, "commit", "-qm", "target")

    target = git(root, "rev-parse", "HEAD")

    original_diff = unified_analysis.list_changed_files
    original_impact = (
        unified_analysis.analyze_git_change_impact
    )

    def checked_diff(repository, before, after):
        assert before == base
        assert after == target
        return original_diff(
            repository,
            before,
            after,
        )

    def checked_impact(repository, before, after):
        assert before == base
        assert after == target
        return original_impact(
            repository,
            before,
            after,
        )

    monkeypatch.setattr(
        unified_analysis,
        "list_changed_files",
        checked_diff,
    )

    monkeypatch.setattr(
        unified_analysis,
        "analyze_git_change_impact",
        checked_impact,
    )

    report = unified_analysis.analyze_repository_changes(
        root,
        "HEAD~1",
        "HEAD",
    )

    assert report.risk_report.base_commit == base
    assert report.risk_report.target_commit == target
    assert len(report.file_changes) == 1
