import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.analysis import unified_analysis
from app.api.routes import analysis as analysis_routes
from app.main import app

client = TestClient(app)
URL = "/api/v1/repositories/full-analysis"


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def write(
    root: Path,
    name: str,
    content: str,
) -> None:
    path = root / name
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    path.write_text(
        content,
        encoding="utf-8",
    )


@pytest.fixture
def workspace(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Path:
    root = tmp_path / "workspaces"
    root.mkdir()

    monkeypatch.setattr(
        analysis_routes,
        "WORKSPACES_DIR",
        root,
    )
    return root


def create_repo(workspace: Path) -> Path:
    root = workspace / "demo-project"
    root.mkdir()

    git(root, "init", "-q")
    git(root, "config", "user.name", "CodeDNA Test")
    git(
        root,
        "config",
        "user.email",
        "codedna@example.test",
    )

    write(root, "app/__init__.py", "")
    write(root, "app/services/__init__.py", "")

    write(
        root,
        "app/services/users.py",
        "def get_user():\n    return 1\n",
    )
    write(
        root,
        "app/auth.py",
        (
            "from app.services.users import get_user\n\n"
            "def login():\n"
            "    return get_user()\n"
        ),
    )
    write(
        root,
        "main.py",
        (
            "from app.auth import login\n\n"
            "def start():\n"
            "    return login()\n"
        ),
    )
    return root


def commit(root: Path, message: str) -> str:
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)
    return git(root, "rev-parse", "HEAD")


def request_analysis(
    base: str,
    target: str,
    repository: str = "demo-project",
):
    return client.post(
        URL,
        json={
            "repository": repository,
            "base_revision": base,
            "target_revision": target,
        },
    )


def test_full_analysis_detects_impact_and_risk(
    workspace: Path,
) -> None:
    root = create_repo(workspace)
    base = commit(root, "base")

    write(
        root,
        "app/services/users.py",
        "def get_user():\n    return 2\n",
    )
    target = commit(root, "modified")

    response = request_analysis(base, target)
    assert response.status_code == 200

    data = response.json()
    summary = data["summary"]

    assert summary["changed_file_count"] == 1
    assert summary["changed_python_file_count"] == 1
    assert summary["changed_symbol_count"] == 1
    assert summary["scored_count"] == 1
    assert summary["highest_level"] == "medium"

    assert data["files"][0]["change_type"] == "modified"
    assert data["symbols"][0]["qualified_name"] == "get_user"
    assert data["symbols"][0]["score"] == 43
    assert data["symbols"][0]["direct_callers"] == [
        "app/auth.py::login",
    ]
    assert data["symbols"][0]["indirect_callers"] == [
        "main.py::start",
    ]
    assert data["methodology"]
    assert data["notes"]


def test_same_commit_returns_empty(
    workspace: Path,
) -> None:
    root = create_repo(workspace)
    revision = commit(root, "base")

    response = request_analysis(revision, revision)

    assert response.status_code == 200
    data = response.json()

    assert data["summary"]["changed_file_count"] == 0
    assert data["summary"]["highest_level"] == "none"
    assert data["files"] == []
    assert data["symbols"] == []


def test_text_change_not_scored(
    workspace: Path,
) -> None:
    root = create_repo(workspace)
    write(root, "README.txt", "before\n")
    base = commit(root, "base")

    write(root, "README.txt", "after\n")
    target = commit(root, "update text")

    response = request_analysis(base, target)

    assert response.status_code == 200
    data = response.json()

    assert data["summary"]["changed_file_count"] == 1
    assert data["summary"]["changed_python_file_count"] == 0
    assert data["summary"]["changed_symbol_count"] == 0
    assert data["summary"]["highest_level"] == "none"
    assert data["notes"]


def test_rename_is_preserved(
    workspace: Path,
) -> None:
    root = create_repo(workspace)

    write(root, "old_notes.txt", "same content\n")
    base = commit(root, "base")

    (root / "old_notes.txt").rename(
        root / "new_notes.txt"
    )
    target = commit(root, "rename")

    response = request_analysis(base, target)
    assert response.status_code == 200

    file_change = response.json()["files"][0]

    assert file_change["change_type"] == "renamed"
    assert file_change["old_path"] == "old_notes.txt"
    assert file_change["new_path"] == "new_notes.txt"


def test_invalid_revision_returns_422(
    workspace: Path,
) -> None:
    root = create_repo(workspace)
    commit(root, "base")

    response = request_analysis(
        "INVALID_REVISION",
        "HEAD",
    )

    assert response.status_code == 422


def test_missing_repository_returns_404(
    workspace: Path,
) -> None:
    response = request_analysis(
        "HEAD",
        "HEAD",
    )

    assert response.status_code == 404


def test_unavailable_workspace_returns_503(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        analysis_routes,
        "WORKSPACES_DIR",
        tmp_path / "missing",
    )

    response = request_analysis(
        "HEAD",
        "HEAD",
    )

    assert response.status_code == 503


def test_path_traversal_is_rejected(
    workspace: Path,
) -> None:
    response = request_analysis(
        "HEAD",
        "HEAD",
        "../outside",
    )

    assert response.status_code == 403


def test_changed_file_limit(
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repo(workspace)
    base = commit(root, "base")

    write(root, "notes.txt", "new\n")
    target = commit(root, "add notes")

    monkeypatch.setattr(
        unified_analysis,
        "MAX_CHANGED_FILES",
        0,
    )

    response = request_analysis(base, target)

    assert response.status_code == 422


def test_request_length_validation(
    workspace: Path,
) -> None:
    response = request_analysis(
        "X" * 129,
        "HEAD",
    )

    assert response.status_code == 422
