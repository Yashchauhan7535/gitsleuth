import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from gitsleuth.git_log import (
    GitRepositoryError,
    filter_excluded_paths,
    load_commit_table,
    resolve_rename_history,
)
from tests.repo_helpers import commit_files, init_git_repo, make_empty_commit, rename_file


def test_parses_numstat_binary_empty_and_rename(tmp_path: Path) -> None:
    repo = init_git_repo(tmp_path / "repo")
    t0 = datetime(2025, 1, 10, 9, 0, tzinfo=timezone.utc)
    commit_files(
        repo,
        {"src/app.py": "a = 1\nb = 2\n", "old.txt": "line1\n"},
        "feat: initial commit",
        author_name="Alice",
        author_email="alice@example.com",
        authored_at=t0,
    )
    make_empty_commit(
        repo,
        "chore: empty milestone",
        author_name="Bob",
        author_email="bob@example.com",
        authored_at=t0 + timedelta(days=1),
    )
    commit_files(
        repo,
        {"src/app.py": "a = 1\nc = 3\nd = 4\n", "assets/logo.bin": b"\x00\x01\x02\xff"},
        "feat: update app and add binary",
        author_name="Alice",
        author_email="alice@example.com",
        authored_at=t0 + timedelta(days=2),
    )
    rename_file(
        repo,
        "old.txt",
        "docs/new.txt",
        "refactor: rename note",
        author_name="Bob",
        author_email="bob@example.com",
        authored_at=t0 + timedelta(days=3),
    )

    commits = load_commit_table(repo)
    assert len(commits) == 4
    assert commits[0].subject == "refactor: rename note"
    assert commits[0].files[0].path == "docs/new.txt"
    assert commits[0].files[0].previous_path == "old.txt"

    unified = resolve_rename_history(commits)
    assert unified[-1].files[0].path == "docs/new.txt"

    filtered = filter_excluded_paths(unified, ("docs/*", "*.bin"))
    assert all(change.path == "src/app.py" for commit in filtered for change in commit.files)

    binary_commit = commits[1]
    by_path = {change.path: change for change in binary_commit.files}
    assert by_path["src/app.py"].insertions == 2
    assert by_path["src/app.py"].deletions == 1
    assert by_path["assets/logo.bin"].is_binary is True
    assert by_path["assets/logo.bin"].lines_changed == 0

    assert commits[2].files == ()
    assert commits[3].author_name == "Alice"


def test_empty_repo_returns_empty_commit_table(tmp_path: Path) -> None:
    repo = init_git_repo(tmp_path / "empty_repo")
    assert load_commit_table(repo) == ()


def test_since_filters_older_commits(tmp_path: Path) -> None:
    repo = init_git_repo(tmp_path / "since_repo")
    now = datetime.now(timezone.utc)
    commit_files(
        repo,
        {"a.py": "x = 1\n"},
        "old commit",
        authored_at=now - timedelta(days=120),
    )
    commit_files(
        repo,
        {"a.py": "x = 2\n"},
        "recent commit",
        authored_at=now - timedelta(days=3),
    )

    recent = load_commit_table(repo, since="30 days ago")
    assert len(recent) == 1
    assert recent[0].subject == "recent commit"


def test_missing_and_non_git_paths_raise_helpful_errors(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist"
    with pytest.raises(GitRepositoryError, match="does not exist"):
        load_commit_table(missing)

    regular_file = tmp_path / "file.txt"
    regular_file.write_text("hi", encoding="utf-8")
    with pytest.raises(GitRepositoryError, match="not a directory"):
        load_commit_table(regular_file)

    plain_dir = tmp_path / "plain_dir"
    plain_dir.mkdir()
    with pytest.raises(GitRepositoryError, match="not a git repository"):
        load_commit_table(plain_dir)


def test_missing_git_executable_raises_helpful_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = tmp_path / "any_dir"
    repo.mkdir()

    def fake_run(*_args: object, **_kwargs: object) -> object:
        raise FileNotFoundError("git not found")

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(GitRepositoryError, match="Git executable was not found"):
        load_commit_table(repo)
