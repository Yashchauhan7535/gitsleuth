import statistics
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

from gitsleuth.bus_factor import analyze_bus_factor, resolve_author_label
from gitsleuth.contributors import analyze_contributors, build_critical_risks
from gitsleuth.coupling import analyze_coupling
from gitsleuth.git_log import filter_excluded_paths, load_commit_table, resolve_rename_history
from gitsleuth.hotspots import analyze_hotspots
from gitsleuth.models import AnalysisConfig, CommitRecord, RepositoryAnalysis
from gitsleuth.rhythm import analyze_commit_rhythm, analyze_weekly_activity


def analyze_repository(
    repo_path: Path,
    since: str | None = None,
    top_limit: int = 15,
    repo_name: str | None = None,
    config: AnalysisConfig | None = None,
) -> RepositoryAnalysis:
    effective_config = config or AnalysisConfig(since=since, top_limit=top_limit)
    resolved_path = repo_path.resolve()
    commits = load_commit_table(resolved_path, since=effective_config.since)
    return analyze_commits(
        commits=commits,
        repo_path=resolved_path,
        since=effective_config.since,
        top_limit=effective_config.top_limit,
        repo_name=repo_name,
        config=effective_config,
    )


def analyze_commits(
    commits: Sequence[CommitRecord],
    repo_path: Path,
    since: str | None = None,
    top_limit: int = 15,
    repo_name: str | None = None,
    analyzed_at: datetime | None = None,
    config: AnalysisConfig | None = None,
) -> RepositoryAnalysis:
    effective_config = config or AnalysisConfig(since=since, top_limit=top_limit)
    normalized_commits = (
        resolve_rename_history(commits) if effective_config.follow_renames else tuple(commits)
    )
    filtered_commits = filter_excluded_paths(
        normalized_commits,
        effective_config.exclude_patterns,
    )

    authors = {resolve_author_label(commit) for commit in filtered_commits}
    touched_files = {
        file_change.path
        for commit in filtered_commits
        for file_change in commit.files
    }
    total_insertions = sum(
        file_change.insertions
        for commit in filtered_commits
        for file_change in commit.files
    )
    total_deletions = sum(
        file_change.deletions
        for commit in filtered_commits
        for file_change in commit.files
    )
    timestamps = [commit.authored_at for commit in filtered_commits]
    commit_file_counts = [commit.file_count for commit in filtered_commits]
    commit_line_counts = [commit.lines_changed for commit in filtered_commits]

    all_hotspots = analyze_hotspots(
        filtered_commits,
        top_limit=None,
        half_life_days=effective_config.half_life_days,
    )
    hotspots = all_hotspots[: effective_config.top_limit]
    bus_factor_all = analyze_bus_factor(
        filtered_commits,
        risk_threshold=effective_config.ownership_risk_threshold,
    )
    bus_factor_risk_count = sum(1 for entry in bus_factor_all if entry.is_at_risk)
    couplings = analyze_coupling(
        filtered_commits,
        top_limit=effective_config.top_limit,
        max_files_per_commit=effective_config.max_files_per_commit,
        min_shared_commits=effective_config.min_shared_commits,
    )
    rhythm = analyze_commit_rhythm(filtered_commits)
    contributors = analyze_contributors(
        filtered_commits,
        bus_factor_all,
        top_limit=effective_config.top_limit,
    )
    weekly_activity = analyze_weekly_activity(filtered_commits)
    critical_risks = build_critical_risks(
        all_hotspots,
        bus_factor_all,
        top_limit=effective_config.top_limit,
    )

    return RepositoryAnalysis(
        repo_name=repo_name or repo_path.name or str(repo_path),
        repo_path=repo_path,
        config=effective_config,
        since=effective_config.since,
        top_limit=effective_config.top_limit,
        analyzed_at=analyzed_at or datetime.now(timezone.utc),
        total_commits=len(filtered_commits),
        total_authors=len(authors),
        total_files=len(touched_files),
        total_insertions=total_insertions,
        total_deletions=total_deletions,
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
        contributors=contributors,
        weekly_activity=weekly_activity,
        critical_risks=critical_risks,
    )
