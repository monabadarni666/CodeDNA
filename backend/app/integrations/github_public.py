"""Bounded, read-only import of small public GitHub repositories."""

import hashlib
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

MAX_GITHUB_SIZE_KB = 10_000
MAX_CLONE_DISK_BYTES = 50 * 1024 * 1024
MAX_COMMITS = 25
CLONE_DEPTH = 25
_OWNER_RE = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?\Z")
_REPO_RE = re.compile(r"[A-Za-z0-9_.-]{1,100}\Z")
_IMPORTED_RE = re.compile(r"gh-[a-z0-9_.-]+-[0-9a-f]{12}\Z")


class GitHubImportError(ValueError):
    def __init__(self, message: str, status_code: int = 422) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class GitHubRef:
    owner: str
    repo: str
    url: str
    git_url: str
    workspace_name: str


@dataclass(frozen=True)
class GitHubCommit:
    sha: str
    subject: str
    authored_at: str


@dataclass(frozen=True)
class GitHubImportResult:
    repository: str
    source_url: str
    reused: bool
    commits: list[GitHubCommit]


class _NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, new_url):
        return None


def parse_github_url(url: str) -> GitHubRef:
    if not isinstance(url, str) or len(url) > 240:
        raise GitHubImportError("Provide a public GitHub repository HTTPS URL")
    try:
        parts = urlsplit(url)
    except ValueError as exc:
        raise GitHubImportError("Invalid GitHub URL") from exc
    if (
        parts.scheme != "https"
        or parts.netloc.lower() != "github.com"
        or parts.query
        or parts.fragment
        or "//" in parts.path
    ):
        raise GitHubImportError("Only https://github.com/owner/repo URLs are supported")
    names = parts.path.strip("/").split("/")
    if len(names) != 2:
        raise GitHubImportError("Expected a GitHub repository URL")
    owner, repo = names
    if repo.lower().endswith(".git"):
        repo = repo[:-4]
    if (
        not _OWNER_RE.fullmatch(owner)
        or not _REPO_RE.fullmatch(repo)
        or repo in (".", "..")
    ):
        raise GitHubImportError("Invalid GitHub owner or repository name")
    digest = hashlib.sha256(f"{owner}/{repo}".casefold().encode()).hexdigest()[:12]
    name = f"gh-{owner.lower()[:24]}-{repo.lower()[:30]}-{digest}"
    return GitHubRef(
        owner=owner,
        repo=repo,
        url=f"https://github.com/{owner}/{repo}",
        git_url=f"https://github.com/{owner}/{repo}.git",
        workspace_name=name,
    )


def _fetch_metadata(ref: GitHubRef) -> dict:
    request = Request(
        f"https://api.github.com/repos/{ref.owner}/{ref.repo}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "CodeDNA-Public-Importer",
        },
    )
    try:
        with build_opener(_NoRedirects()).open(request, timeout=10) as response:
            raw = response.read(1_000_001)
    except HTTPError as exc:
        if exc.code == 404:
            raise GitHubImportError("Public GitHub repository not found", 404) from exc
        raise GitHubImportError("GitHub API unavailable or rate-limited", 502) from exc
    except (URLError, OSError, TimeoutError) as exc:
        raise GitHubImportError("Unable to reach GitHub API", 502) from exc
    if len(raw) > 1_000_000:
        raise GitHubImportError("GitHub API response is too large", 502)
    try:
        data = json.loads(raw)
    except (UnicodeError, ValueError) as exc:
        raise GitHubImportError("Invalid GitHub API response", 502) from exc
    if not isinstance(data, dict):
        raise GitHubImportError("Invalid GitHub API response", 502)
    return data


def _validate_metadata(ref: GitHubRef, data: dict) -> None:
    if data.get("private") is not False:
        raise GitHubImportError("Only public GitHub repositories are supported", 403)
    if str(data.get("full_name", "")).casefold() != (
        f"{ref.owner}/{ref.repo}".casefold()
    ):
        raise GitHubImportError("GitHub repository identity did not match", 422)
    size = data.get("size")
    if type(size) is not int or size < 0 or size > MAX_GITHUB_SIZE_KB:
        raise GitHubImportError("Repository exceeds the import size limit", 422)


def _run_git(workdir: Path, *args: str, timeout: int = 15) -> bytes:
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(
        GIT_TERMINAL_PROMPT="0",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
    )
    try:
        result = subprocess.run(
            [
                "git",
                "-c",
                "credential.helper=",
                "-c",
                "http.followRedirects=false",
                "-c",
                "protocol.file.allow=never",
                "-c",
                "protocol.ext.allow=never",
                *args,
            ],
            cwd=workdir,
            capture_output=True,
            check=False,
            timeout=timeout,
            env=env,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GitHubImportError("Git operation failed or timed out", 502) from exc
    if result.returncode != 0:
        raise GitHubImportError("Git operation could not be completed", 422)
    return result.stdout


def _clone_repository(ref: GitHubRef, destination: Path) -> None:
    _run_git(
        destination.parent,
        "clone",
        "--no-checkout",
        "--single-branch",
        f"--depth={CLONE_DEPTH}",
        "--no-tags",
        "--quiet",
        ref.git_url,
        str(destination),
        timeout=90,
    )


def _check_disk_size(root: Path) -> None:
    total = 0
    for directory, _, files in os.walk(root, followlinks=False):
        for filename in files:
            path = Path(directory) / filename
            total += path.lstat().st_size
            if total > MAX_CLONE_DISK_BYTES:
                raise GitHubImportError("Imported repository exceeds disk size limit")


def list_recent_commits(root: Path) -> list[GitHubCommit]:
    raw = _run_git(
        root,
        "log",
        f"--max-count={MAX_COMMITS}",
        "-z",
        "--format=%H%x1f%s%x1f%aI",
    )
    if len(raw) > 64_000:
        raise GitHubImportError("Git commit metadata is too large")
    commits = []
    for record in raw.split(b"\x00"):
        if not record:
            continue
        parts = record.decode("utf-8", "replace").split("\x1f")
        if len(parts) != 3 or not re.fullmatch(r"[0-9a-f]{40,64}", parts[0]):
            raise GitHubImportError("Invalid Git commit metadata")
        commits.append(
            GitHubCommit(
                sha=parts[0],
                subject=parts[1][:200],
                authored_at=parts[2],
            )
        )
    return commits


def _existing_import(ref: GitHubRef, destination: Path) -> GitHubImportResult:
    if destination.is_symlink() or not destination.is_dir():
        raise GitHubImportError("Workspace import path is already occupied", 409)
    try:
        origin = _run_git(destination, "remote", "get-url", "origin").decode().strip()
        if origin.casefold() != ref.git_url.casefold():
            raise GitHubImportError("Workspace import path is already occupied", 409)
        commits = list_recent_commits(destination)
    except GitHubImportError as exc:
        raise GitHubImportError("Workspace import path is already occupied", 409) from exc
    return GitHubImportResult(ref.workspace_name, ref.url, True, commits)


def import_public_repository(workspace_root: Path, url: str) -> GitHubImportResult:
    ref = parse_github_url(url)
    workspace = Path(workspace_root)
    if workspace.is_symlink() or not workspace.is_dir():
        raise GitHubImportError("Workspace directory is unavailable", 503)
    destination = workspace / ref.workspace_name
    lock_path = workspace / f".{ref.workspace_name}.import.lock"
    try:
        fd = os.open(lock_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise GitHubImportError("Repository import already in progress", 409) from exc
    except OSError as exc:
        raise GitHubImportError("Unable to reserve import workspace", 503) from exc
    try:
        os.close(fd)
        # Recheck public visibility even for previously imported repositories.
        _validate_metadata(ref, _fetch_metadata(ref))
        if destination.exists() or destination.is_symlink():
            return _existing_import(ref, destination)
        with TemporaryDirectory(prefix=".codedna-gh-", dir=workspace) as temp:
            candidate = Path(temp) / "repository"
            _clone_repository(ref, candidate)
            if candidate.is_symlink() or not (candidate / ".git").is_dir():
                raise GitHubImportError("Git clone did not create a valid repository")
            _check_disk_size(candidate)
            commits = list_recent_commits(candidate)
            if not commits:
                raise GitHubImportError("Repository does not contain commits")
            if destination.exists() or destination.is_symlink():
                raise GitHubImportError("Workspace import path is already occupied", 409)
            candidate.rename(destination)
        return GitHubImportResult(ref.workspace_name, ref.url, False, commits)
    finally:
        lock_path.unlink(missing_ok=True)


def list_imported_commits(root: Path, repository: str) -> list[GitHubCommit]:
    if not _IMPORTED_RE.fullmatch(repository):
        raise GitHubImportError("Not a CodeDNA GitHub import", 404)
    origin = _run_git(root, "remote", "get-url", "origin").decode().strip()
    try:
        ref = parse_github_url(origin)
    except GitHubImportError as exc:
        raise GitHubImportError("Invalid imported repository", 422) from exc
    if ref.workspace_name != repository:
        raise GitHubImportError("Imported repository identity mismatch", 422)
    _validate_metadata(ref, _fetch_metadata(ref))
    return list_recent_commits(root)
