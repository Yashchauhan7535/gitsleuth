import os
import subprocess
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path


def run_git_command(
    repo_path: Path,
    args: list[str],
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=repo_path,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )


def init_git_repo(repo_path: Path) -> Path:
    repo_path.mkdir(parents=True, exist_ok=True)
    run_git_command(repo_path, ["init"])
    run_git_command(repo_path, ["config", "user.name", "Test User"])
    run_git_command(repo_path, ["config", "user.email", "test@example.com"])
    return repo_path


def commit_env(
    author_name: str,
    author_email: str,
    authored_at: datetime | None,
) -> dict[str, str]:
    timestamp = (authored_at or datetime(2025, 6, 1, 12, 0, tzinfo=timezone.utc)).isoformat()
    env = os.environ.copy()
    env.update(
        {
            "GIT_AUTHOR_NAME": author_name,
            "GIT_AUTHOR_EMAIL": author_email,
            "GIT_AUTHOR_DATE": timestamp,
            "GIT_COMMITTER_NAME": author_name,
            "GIT_COMMITTER_EMAIL": author_email,
            "GIT_COMMITTER_DATE": timestamp,
        }
    )
    return env


def commit_files(
    repo_path: Path,
    files: Mapping[str, str | bytes],
    message: str,
    author_name: str = "Alice",
    author_email: str = "alice@example.com",
    authored_at: datetime | None = None,
) -> None:
    for relative_path, content in files.items():
        target = repo_path / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8")

    run_git_command(repo_path, ["add", "--all"])
    env = commit_env(author_name, author_email, authored_at)
    run_git_command(repo_path, ["commit", "-m", message], env=env)


def make_empty_commit(
    repo_path: Path,
    message: str,
    author_name: str = "Alice",
    author_email: str = "alice@example.com",
    authored_at: datetime | None = None,
) -> None:
    env = commit_env(author_name, author_email, authored_at)
    run_git_command(repo_path, ["commit", "--allow-empty", "-m", message], env=env)


def rename_file(
    repo_path: Path,
    old_path: str,
    new_path: str,
    message: str,
    author_name: str = "Alice",
    author_email: str = "alice@example.com",
    authored_at: datetime | None = None,
) -> None:
    target = repo_path / new_path
    target.parent.mkdir(parents=True, exist_ok=True)
    run_git_command(repo_path, ["mv", old_path, new_path])
    env = commit_env(author_name, author_email, authored_at)
    run_git_command(repo_path, ["commit", "-m", message], env=env)
