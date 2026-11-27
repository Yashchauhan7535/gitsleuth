from collections import defaultdict
from collections.abc import Sequence

from gitsleuth.models import AuthorShare, BusFactorEntry, CommitRecord

OWNERSHIP_RISK_THRESHOLD = 0.80


def resolve_author_label(commit: CommitRecord) -> str:
    return commit.author_name.strip() or commit.author_email.strip() or "Unknown"


def build_author_shares(
    author_changes: dict[str, int],
) -> tuple[AuthorShare, ...]:
    total = sum(author_changes.values())
    ordered = sorted(
        author_changes.items(),
        key=lambda pair: (-pair[1], pair[0]),
    )
    return tuple(
        AuthorShare(
            author=author,
            changes=changes,
            share=changes / total if total > 0 else 0.0,
        )
        for author, changes in ordered
    )


def compute_effective_authors(shares: Sequence[AuthorShare]) -> float:
    hhi = sum(entry.share * entry.share for entry in shares)
    if hhi <= 0.0:
        return 0.0
    return 1.0 / hhi


def analyze_bus_factor(
    commits: Sequence[CommitRecord],
    risk_threshold: float = OWNERSHIP_RISK_THRESHOLD,
) -> tuple[BusFactorEntry, ...]:
    if not commits:
        return ()

    line_changes: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    commit_touches: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

    for commit in commits:
        author = resolve_author_label(commit)
        seen_paths: set[str] = set()
        for file_change in commit.files:
            path = file_change.path
            line_changes[path][author] += file_change.lines_changed
            if path not in seen_paths:
                seen_paths.add(path)
                commit_touches[path][author] += 1

    entries: list[BusFactorEntry] = []
    for path in sorted(commit_touches):
        per_author_lines = line_changes[path]
        total_lines = sum(per_author_lines.values())
        metric = per_author_lines if total_lines > 0 else commit_touches[path]
        shares = build_author_shares(metric)
        top = shares[0]
        total_changes = sum(metric.values())
        entries.append(
            BusFactorEntry(
                path=path,
                top_author=top.author,
                top_author_share=top.share,
                top_author_changes=top.changes,
                total_changes=total_changes,
                author_count=len(shares),
                effective_authors=compute_effective_authors(shares),
                is_at_risk=top.share > risk_threshold,
                author_shares=shares,
            )
        )

    entries.sort(
        key=lambda entry: (
            -entry.top_author_share,
            -entry.total_changes,
            entry.path,
        )
    )
    return tuple(entries)
