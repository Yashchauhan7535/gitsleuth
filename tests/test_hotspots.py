from datetime import datetime, timedelta, timezone
from pathlib import Path

from gitsleuth.git_log import load_commit_table
from gitsleuth.hotspots import analyze_hotspots
from tests.repo_helpers import commit_files, init_git_repo


def test_hotspots_rank_recent_high_churn_above_stale_and_quiet(tmp_path: Path) -> None:
    repo = init_git_repo(tmp_path / "hotspots_repo")
    base = datetime(2025, 1, 1, 10, 0, tzinfo=timezone.utc)

    for idx in range(4):
        commit_files(
            repo,
            {
                "stale.py": "\n".join(
                    [f"s_{line} = {idx}" for line in range(1, 21)]
                )
                + "\n"
            },
            f"stale edit {idx}",
            authored_at=base + timedelta(days=idx),
        )

    recent_base = base + timedelta(days=270)
    for idx in range(4):
        commit_files(
            repo,
            {
                "hot.py": "\n".join(
                    [f"h_{line} = {idx}" for line in range(1, 21)]
                )
                + "\n"
            },
            f"hot edit {idx}",
            authored_at=recent_base + timedelta(days=idx),
        )

    commit_files(
        repo,
        {"quiet.py": "q = 1\n"},
        "quiet edit",
        authored_at=recent_base + timedelta(days=4),
    )

    commits = load_commit_table(repo)
    ranked = analyze_hotspots(commits, top_limit=2)

    assert len(ranked) == 2
    assert ranked[0].path == "hot.py"
    assert ranked[0].normalized_score == 100.0
    assert ranked[0].refactor_ratio > 0.0
    assert ranked[1].path == "stale.py"
    assert ranked[0].commits == 4
    assert ranked[1].commits == 4
    assert ranked[0].weighted_commits > ranked[1].weighted_commits
    assert ranked[0].score > ranked[1].score


def test_hotspots_handle_empty_commits() -> None:
    assert analyze_hotspots(()) == ()
