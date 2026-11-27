import statistics
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

from gitsleuth.bus_factor import analyze_bus_factor, resolve_author_label
from gitsleuth.coupling import analyze_coupling
from gitsleuth.git_log import load_commit_table
from gitsleuth.hotspots import analyze_hotspots
from gitsleuth.models import CommitRecord, RepositoryAnalysis
from gitsleuth.rhythm import analyze_commit_rhythm


def analyze_repository(
    repo_path: Path,
    since: str | None = None,
    top_limit: int = 15,
    repo_name: str | None = None,
) -> RepositoryAnalysis:
    resolved_path = repo_path.resolve()
    commits = load_commit_table(resolved_path, since=since)
    return analyze_commits(
        commits=commits,
        repo_path=resolved_path,
        since=since,
        top_limit=top_limit,
        repo_name=repo_name,
    )


def analyze_commits(
    commits: Sequence[CommitRecord],
    repo_path: Path,
    since: str | None = None,
    top_limit: int = 15,
    repo_name: str | None = None,
    analyzed_at: datetime | None = None,
) -> RepositoryAnalysis:
    authors = {resolve_author_label(commit) for commit in commits}
    touched_files = {
        file_change.path
        for commit in commits
        for file_change in commit.files
    }
    timestamps = [commit.authored_at for commit in commits]
    commit_file_counts = [commit.file_count for commit in commits]
    commit_line_counts = [commit.lines_changed for commit in commits]

    hotspots = analyze_hotspots(commits, top_limit=top_limit)
    bus_factor_all = analyze_bus_factor(commits)
    bus_factor_risk_count = sum(1 for entry in bus_factor_all if entry.is_at_risk)
    couplings = analyze_coupling(commits, top_limit=top_limit)
    rhythm = analyze_commit_rhythm(commits)

    return RepositoryAnalysis(
        repo_name=repo_name or repo_path.name or str(repo_path),
        repo_path=repo_path,
        since=since,
        top_limit=top_limit,
        analyzed_at=analyzed_at or datetime.now(timezone.utc),
        total_commits=len(commits),
        total_authors=len(authors),
        total_files=len(touched_files),
        first_commit_at=min(timestamps) if timestamps else None,
        last_commit_at=max(timestamps) if timestamps else None,
        median_commit_files=float(statistics.median(commit_file_counts))
        if commit_file_counts
        else 0.0,
        median_commit_lines=float(statistics.median(commit_line_counts))
        if commit_line_counts
        else 0.0,
        hotspots=hotspots,
        bus_factor=bus_factor_all,
        bus_factor_risk_count=bus_factor_risk_count,
        couplings=couplings,
        rhythm=rhythm,
    )
