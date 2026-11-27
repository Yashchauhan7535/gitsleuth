from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from gitsleuth.coupling import analyze_coupling
from gitsleuth.git_log import load_commit_table
from tests.repo_helpers import commit_files, init_git_repo


def test_coupling_scores_and_ignores_commits_over_50_files(tmp_path: Path) -> None:
    repo = init_git_repo(tmp_path / "coupling_repo")
    t0 = datetime(2025, 5, 1, 10, 0, tzinfo=timezone.utc)

    for idx in range(3):
        commit_files(
            repo,
            {"api.py": f"v = {idx}\n", "schema.py": f"s = {idx}\n"},
            f"paired change {idx}",
            authored_at=t0 + timedelta(days=idx),
        )

    commit_files(
        repo,
        {"api.py": "v = 99\n"},
        "api only change",
        authored_at=t0 + timedelta(days=4),
    )

    fifty_files = {f"fifty_{i:02d}.py": "x = 1\n" for i in range(50)}
    commit_files(
        repo,
        fifty_files,
        "exactly 50 files commit",
        authored_at=t0 + timedelta(days=5),
    )
    commit_files(
        repo,
        {"fifty_00.py": "x = 2\n", "fifty_01.py": "x = 2\n"},
        "pair from 50-file group",
        authored_at=t0 + timedelta(days=6),
    )

    for bulk_round in range(2):
        fifty_one_files = {
            f"bulk_{i:02d}.py": f"b = {bulk_round}\n" for i in range(51)
        }
        commit_files(
            repo,
            fifty_one_files,
            f"huge 51-file commit {bulk_round}",
            authored_at=t0 + timedelta(days=7 + bulk_round),
        )

    pairs = analyze_coupling(load_commit_table(repo), top_limit=20)
    pair_map = {(pair.file_a, pair.file_b): pair for pair in pairs}

    assert ("api.py", "schema.py") in pair_map
    api_schema = pair_map[("api.py", "schema.py")]
    assert api_schema.shared_commits == 3
    assert api_schema.support == 3 / 6
    assert api_schema.confidence_a_to_b == 3 / 4
    assert api_schema.confidence_b_to_a == 1.0
    assert api_schema.confidence == 1.0
    assert api_schema.jaccard == pytest.approx(3 / 4)
    assert api_schema.lift == pytest.approx(1.5)

    assert ("fifty_00.py", "fifty_01.py") in pair_map
    assert ("bulk_00.py", "bulk_01.py") not in pair_map
