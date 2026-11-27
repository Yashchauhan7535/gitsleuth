from collections import Counter
from collections.abc import Sequence
from itertools import combinations

from gitsleuth.models import CommitRecord, CouplingPair

MAX_FILES_PER_COMMIT = 50
DEFAULT_MIN_SHARED_COMMITS = 2


def extract_eligible_commit_paths(
    commits: Sequence[CommitRecord],
    max_files_per_commit: int,
) -> list[list[str]]:
    eligible: list[list[str]] = []
    for commit in commits:
        unique_paths = sorted({file_change.path for file_change in commit.files})
        if 1 <= len(unique_paths) <= max_files_per_commit:
            eligible.append(unique_paths)
    return eligible


def analyze_coupling(
    commits: Sequence[CommitRecord],
    top_limit: int = 15,
    max_files_per_commit: int = MAX_FILES_PER_COMMIT,
    min_shared_commits: int = DEFAULT_MIN_SHARED_COMMITS,
) -> tuple[CouplingPair, ...]:
    eligible_commits = extract_eligible_commit_paths(commits, max_files_per_commit)
    total_considered = len(eligible_commits)
    if total_considered == 0:
        return ()

    file_commit_counts: Counter[str] = Counter()
    pair_commit_counts: Counter[tuple[str, str]] = Counter()

    for paths in eligible_commits:
        for path in paths:
            file_commit_counts[path] += 1
        for pair in combinations(paths, 2):
            pair_commit_counts[pair] += 1

    pairs: list[CouplingPair] = []
    for (file_a, file_b), shared_commits in pair_commit_counts.items():
        if shared_commits < min_shared_commits:
            continue
        file_a_commits = file_commit_counts[file_a]
        file_b_commits = file_commit_counts[file_b]
        support = shared_commits / total_considered
        confidence_a_to_b = shared_commits / file_a_commits
        confidence_b_to_a = shared_commits / file_b_commits
        union_commits = file_a_commits + file_b_commits - shared_commits
        jaccard = shared_commits / union_commits if union_commits > 0 else 0.0
        denominator = file_a_commits * file_b_commits
        lift = (shared_commits * total_considered) / denominator if denominator > 0 else 0.0
        pairs.append(
            CouplingPair(
                file_a=file_a,
                file_b=file_b,
                shared_commits=shared_commits,
                file_a_commits=file_a_commits,
                file_b_commits=file_b_commits,
                support=support,
                confidence=max(confidence_a_to_b, confidence_b_to_a),
                confidence_a_to_b=confidence_a_to_b,
                confidence_b_to_a=confidence_b_to_a,
                jaccard=jaccard,
                lift=lift,
            )
        )

    pairs.sort(
        key=lambda pair: (
            -pair.shared_commits,
            -pair.confidence,
            -pair.lift,
            -pair.support,
            pair.file_a,
            pair.file_b,
        )
    )
    return tuple(pairs[:top_limit])
