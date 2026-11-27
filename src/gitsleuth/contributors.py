from collections import defaultdict
from collections.abc import Sequence

from gitsleuth.bus_factor import resolve_author_label
from gitsleuth.models import (
    AuthorSummary,
    BusFactorEntry,
    CommitRecord,
    CriticalRiskEntry,
    HotspotEntry,
)


def analyze_contributors(
    commits: Sequence[CommitRecord],
    bus_factor_entries: Sequence[BusFactorEntry],
    top_limit: int = 15,
) -> tuple[AuthorSummary, ...]:
    if not commits:
        return ()

    commit_counts: dict[str, int] = defaultdict(int)
    files_by_author: dict[str, set[str]] = defaultdict(set)
    insertions_by_author: dict[str, int] = defaultdict(int)
    deletions_by_author: dict[str, int] = defaultdict(int)
    risk_files_by_author: dict[str, int] = defaultdict(int)

    for commit in commits:
        author = resolve_author_label(commit)
        commit_counts[author] += 1
        for change in commit.files:
            files_by_author[author].add(change.path)
            insertions_by_author[author] += change.insertions
            deletions_by_author[author] += change.deletions

    for entry in bus_factor_entries:
        if entry.is_at_risk:
            risk_files_by_author[entry.top_author] += 1

    summaries = [
        AuthorSummary(
            author=author,
            commits=commit_counts[author],
            files_touched=len(files_by_author[author]),
            insertions=insertions_by_author[author],
            deletions=deletions_by_author[author],
            sole_risk_files=risk_files_by_author[author],
        )
        for author in commit_counts
    ]
    summaries.sort(
        key=lambda item: (
            -item.commits,
            -(item.insertions + item.deletions),
            item.author,
        )
    )
    return tuple(summaries[:top_limit])


def build_critical_risks(
    hotspots: Sequence[HotspotEntry],
    bus_factor_entries: Sequence[BusFactorEntry],
    top_limit: int = 10,
) -> tuple[CriticalRiskEntry, ...]:
    if not hotspots or not bus_factor_entries:
        return ()

    bus_by_path = {entry.path: entry for entry in bus_factor_entries}
    risks: list[CriticalRiskEntry] = []

    for hotspot in hotspots:
        ownership = bus_by_path.get(hotspot.path)
        if ownership is None or not ownership.is_at_risk:
            continue
        risk_index = hotspot.normalized_score * ownership.top_author_share
        risks.append(
            CriticalRiskEntry(
                path=hotspot.path,
                hotspot_score=hotspot.score,
                normalized_hotspot=hotspot.normalized_score,
                top_author=ownership.top_author,
                top_author_share=ownership.top_author_share,
                commits=hotspot.commits,
                lines_changed=hotspot.lines_changed,
                risk_index=risk_index,
            )
        )

    risks.sort(
        key=lambda item: (
            -item.risk_index,
            -item.hotspot_score,
            item.path,
        )
    )
    return tuple(risks[:top_limit])
