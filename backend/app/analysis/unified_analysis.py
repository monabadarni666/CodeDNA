from dataclasses import dataclass
from pathlib import Path

from app.analysis.git_change_impact import (
    analyze_git_change_impact,
)
from app.analysis.git_diff_analyzer import (
    GitDiffError,
    GitFileChange,
    _revision_hash,
    list_changed_files,
)
from app.analysis.risk_scoring import (
    ChangeRiskReport,
    rank_change_risks,
)

MAX_CHANGED_FILES = 200


@dataclass(frozen=True)
class UnifiedAnalysisReport:
    file_changes: list[GitFileChange]
    risk_report: ChangeRiskReport
    changed_python_file_count: int
    notes: list[str]


def analyze_repository_changes(
    repository_root: str | Path,
    base_revision: str,
    target_revision: str,
) -> UnifiedAnalysisReport:
    root = Path(repository_root).expanduser()

    # Resolve mutable Git references once.
    # All following operations use fixed commit IDs.
    base_commit = _revision_hash(
        root,
        base_revision,
    )

    target_commit = _revision_hash(
        root,
        target_revision,
    )

    file_changes = list_changed_files(
        root,
        base_commit,
        target_commit,
    )

    if len(file_changes) > MAX_CHANGED_FILES:
        raise GitDiffError(
            "Comparison exceeds the changed-file limit"
        )

    impact_report = analyze_git_change_impact(
        root,
        base_commit,
        target_commit,
    )

    risk_report = rank_change_risks(
        impact_report
    )

    changed_python_files = sum(
        1
        for change in file_changes
        if (
            (change.old_path or "").endswith(".py")
            or (change.new_path or "").endswith(".py")
        )
    )

    notes: list[str] = []

    if file_changes and not risk_report.items:
        notes.append(
            "Files changed, but no changed Python "
            "function or method definitions were "
            "detected. This does not imply no impact."
        )

    if risk_report.unknown_count:
        notes.append(
            "Some changed symbols could not be "
            "matched to supported graph nodes."
        )

    if file_changes:
        notes.append(
            "Risk scores are deterministic heuristics, "
            "not probabilities of defects. Module-level "
            "changes, dynamic calls and unsupported "
            "dependencies may be missed."
        )

    return UnifiedAnalysisReport(
        file_changes=file_changes,
        risk_report=risk_report,
        changed_python_file_count=(
            changed_python_files
        ),
        notes=notes,
    )
