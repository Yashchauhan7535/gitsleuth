import math
from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime, timezone

from gitsleuth.models import CommitRecord, HotspotEntry

DEFAULT_HALF_LIFE_DAYS = 90.0


def compute_recency_weight(
    authored_at: datetime,
    reference_time: datetime,
    half_life_days: float = DEFAULT_HALF_LIFE_DAYS,
) -> float:
    authored_utc = authored_at.astimezone(timezone.utc)
    reference_utc = reference_time.astimezone(timezone.utc)
    age_days = max(0.0, (reference_utc - authored_utc).total_seconds() / 86400.0)
    return 0.5 ** (age_days / half_life_days)


def compute_hotspot_score(weighted_commits: float, lines_changed: int) -> float:
    return weighted_commits * (1.0 + math.log1p(lines_changed))


def analyze_hotspots(
    commits: Sequence[CommitRecord],
    top_limit: int = 15,
    half_life_days: float = DEFAULT_HALF_LIFE_DAYS,
    reference_time: datetime | None = None,
) -> tuple[HotspotEntry, ...]:
    if not commits:
        return ()

    effective_reference = reference_time or max(commit.authored_at for commit in commits)
    commit_counts: dict[str, int] = defaultdict(int)
    weighted_counts: dict[str, float] = defaultdict(float)
    insertions_by_file: dict[str, int] = defaultdict(int)
    deletions_by_file: dict[str, int] = defaultdict(int)
    latest_touch: dict[str, datetime] = {}

    for commit in commits:
        weight = compute_recency_weight(
            commit.authored_at,
            effective_reference,
            half_life_days=half_life_days,
        )
        seen_paths: set[str] = set()
        for file_change in commit.files:
            path = file_change.path
            insertions_by_file[path] += file_change.insertions
            deletions_by_file[path] += file_change.deletions
            if path not in seen_paths:
                seen_paths.add(path)
                commit_counts[path] += 1
                weighted_counts[path] += weight
            previous = latest_touch.get(path)
            if previous is None or commit.authored_at > previous:
                latest_touch[path] = commit.authored_at

    entries: list[HotspotEntry] = []
    for path, commits_total in commit_counts.items():
        insertions = insertions_by_file[path]
        deletions = deletions_by_file[path]
        lines_changed = insertions + deletions
        weighted_commits = weighted_counts[path]
        entries.append(
            HotspotEntry(
                path=path,
                score=compute_hotspot_score(weighted_commits, lines_changed),
                commits=commits_total,
                weighted_commits=weighted_commits,
                lines_changed=lines_changed,
                insertions=insertions,
                deletions=deletions,
                last_changed=latest_touch[path],
            )
        )

    entries.sort(
        key=lambda entry: (
            -entry.score,
            -entry.commits,
            -entry.lines_changed,
            entry.path,
        )
    )
    return tuple(entries[:top_limit])
