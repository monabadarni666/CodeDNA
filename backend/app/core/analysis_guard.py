import re
from threading import BoundedSemaphore

# Limit concurrent heavy analyses in one server process.
MAX_CONCURRENT_ANALYSES = 2

ANALYSIS_SLOTS = BoundedSemaphore(
    value=MAX_CONCURRENT_ANALYSES
)

# Supported examples:
# HEAD, HEAD~1, HEAD^2, main, feature/login,
# refs/tags/v1.0, and commit hashes.
_REVISION_PATTERN = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9._/-]*(?:[~^][0-9]{0,3})?\Z"
)


def valid_revision(revision: str) -> bool:
    if not isinstance(revision, str):
        return False

    if not 1 <= len(revision) <= 128:
        return False

    if _REVISION_PATTERN.fullmatch(revision) is None:
        return False

    if ".." in revision or "//" in revision:
        return False

    return not revision.endswith(("/", "."))
