from datetime import datetime, timedelta, timezone
from pathlib import Path

from gitsleuth.git_log import load_commit_table
from gitsleuth.rhythm import analyze_commit_rhythm
from tests.repo_helpers import commit_files, init_git_repo


def test_commit_rhythm_7x24_matrix_uses_author_local_time(tmp_path: Path) -> None:
    repo = init_git_repo(tmp_path / "rhythm_repo")

    monday_ist = datetime(2025, 6, 2, 9, 30, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    wednesday_edt_1 = datetime(2025, 6, 4, 14, 15, tzinfo=timezone(timedelta(hours=-4)))
    wednesday_edt_2 = datetime(2025, 6, 11, 14, 45, tzinfo=timezone(timedelta(hours=-4)))
    sunday_utc = datetime(2025, 6, 8, 23, 5, tzinfo=timezone.utc)

    commit_files(repo, {"a.py": "1\n"}, "mon morning", authored_at=monday_ist)
    commit_files(repo, {"a.py": "2\n"}, "wed afternoon 1", authored_at=wednesday_edt_1)
    commit_files(repo, {"a.py": "3\n"}, "sun night", authored_at=sunday_utc)
    commit_files(repo, {"a.py": "4\n"}, "wed afternoon 2", authored_at=wednesday_edt_2)

    rhythm = analyze_commit_rhythm(load_commit_table(repo))

    assert len(rhythm.matrix) == 7
    assert all(len(row) == 24 for row in rhythm.matrix)
    assert rhythm.total_commits == 4
    assert rhythm.matrix[0][9] == 1
    assert rhythm.matrix[2][14] == 2
    assert rhythm.matrix[6][23] == 1
    assert rhythm.busiest_day == "Wed"
    assert rhythm.busiest_hour == 14
    assert rhythm.busiest_count == 2
    assert rhythm.max_count == 2
