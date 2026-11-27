import subprocess
from collections.abc import Sequence
from datetime import datetime
from fnmatch import fnmatch
from pathlib import Path

from gitsleuth.models import CommitRecord, FileChange

GIT_LOG_FORMAT = "%x1e%H%x1f%aN%x1f%aE%x1f%aI%x1f%s"


class GitRepositoryError(RuntimeError):
    pass


def load_commit_table(repo_path: Path, since: str | None = None) -> tuple[CommitRecord, ...]:
    target = repo_path.resolve()
    if not target.exists():
        raise GitRepositoryError(f"Repository path does not exist: {target}")
    if not target.is_dir():
        raise GitRepositoryError(f"Repository path is not a directory: {target}")

    raw_output = run_git_log(target, since)
    return parse_git_log_output(raw_output)


def run_git_log(repo_path: Path, since: str | None) -> str:
    command = [
        "git",
        "-c",
        "core.quotePath=false",
        "log",
        "-z",
        "--numstat",
        f"--format={GIT_LOG_FORMAT}",
    ]
    if since:
        command.append(f"--since={since}")

    try:
        result = subprocess.run(
            command,
            cwd=repo_path,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except FileNotFoundError as exc:
        raise GitRepositoryError(
            "Git executable was not found on PATH. Install Git and try again."
        ) from exc
    except OSError as exc:
        raise GitRepositoryError(f"Failed to execute git in {repo_path}: {exc}") from exc

    if result.returncode != 0:
        stderr = result.stderr.strip()
        if "does not have any commits yet" in stderr.lower():
            return ""
        raise map_git_error(repo_path, result.returncode, stderr)

    return result.stdout


def map_git_error(repo_path: Path, returncode: int, message: str) -> GitRepositoryError:
    lowered = message.lower()
    if "not a git repository" in lowered:
        return GitRepositoryError(
            f"Path is not a git repository: {repo_path}. "
            "Pass a directory inside a git repository or run with --demo."
        )
    detail = message or f"git log exited with status {returncode}"
    return GitRepositoryError(f"Unable to read git history for {repo_path}: {detail}")


def parse_git_log_output(raw_output: str) -> tuple[CommitRecord, ...]:
    if not raw_output:
        return ()

    commits: list[CommitRecord] = []
    for chunk in raw_output.split("\x1e"):
        if not chunk:
            continue
        record = parse_commit_chunk(chunk)
        if record is not None:
            commits.append(record)
    return tuple(commits)


def parse_commit_chunk(chunk: str) -> CommitRecord | None:
    tokens = chunk.split("\x00")
    if not tokens or not tokens[0]:
        return None

    header_parts = tokens[0].split("\x1f", 4)
    if len(header_parts) != 5:
        return None

    sha, author_name, author_email, authored_at_raw, subject = header_parts
    authored_at = parse_iso_timestamp(authored_at_raw)
    files = parse_numstat_tokens(tokens[1:])
    return CommitRecord(
        sha=sha,
        author_name=author_name,
        author_email=author_email,
        authored_at=authored_at,
        subject=subject,
        files=files,
    )


def parse_iso_timestamp(raw_timestamp: str) -> datetime:
    normalized = f"{raw_timestamp[:-1]}+00:00" if raw_timestamp.endswith("Z") else raw_timestamp
    return datetime.fromisoformat(normalized)


def parse_numstat_tokens(tokens: list[str]) -> tuple[FileChange, ...]:
    changes: list[FileChange] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if index == 0 and token.startswith("\n"):
            token = token[1:]
        if not token:
            index += 1
            continue

        parts = token.split("\t", 2)
        if len(parts) != 3:
            index += 1
            continue

        added_raw, deleted_raw, path = parts
        previous_path: str | None = None
        if not path:
            if index + 2 >= len(tokens):
                break
            previous_path = tokens[index + 1]
            path = tokens[index + 2]
            index += 3
        else:
            index += 1

        is_binary = added_raw == "-" or deleted_raw == "-"
        insertions = 0 if is_binary else int(added_raw)
        deletions = 0 if is_binary else int(deleted_raw)
        changes.append(
            FileChange(
                path=path,
                insertions=insertions,
                deletions=deletions,
                is_binary=is_binary,
                previous_path=previous_path,
            )
        )
    return tuple(changes)


def resolve_rename_history(commits: Sequence[CommitRecord]) -> tuple[CommitRecord, ...]:
    if not commits:
        return ()

    rename_targets: dict[str, str] = {}
    resolved: list[CommitRecord] = []

    for commit in commits:
        updated_files: list[FileChange] = []
        for change in commit.files:
            canonical_path = rename_targets.get(change.path, change.path)
            if change.previous_path is not None:
                rename_targets[change.previous_path] = canonical_path
            updated_files.append(
                FileChange(
                    path=canonical_path,
                    insertions=change.insertions,
                    deletions=change.deletions,
                    is_binary=change.is_binary,
                    previous_path=change.previous_path,
                )
            )
        resolved.append(
            CommitRecord(
                sha=commit.sha,
                author_name=commit.author_name,
                author_email=commit.author_email,
                authored_at=commit.authored_at,
                subject=commit.subject,
                files=tuple(updated_files),
            )
        )
    return tuple(resolved)


def filter_excluded_paths(
    commits: Sequence[CommitRecord],
    exclude_patterns: Sequence[str],
) -> tuple[CommitRecord, ...]:
    if not exclude_patterns:
        return tuple(commits)

    filtered: list[CommitRecord] = []
    for commit in commits:
        kept_files = tuple(
            change
            for change in commit.files
            if not any(fnmatch(change.path, pattern) for pattern in exclude_patterns)
        )
        filtered.append(
            CommitRecord(
                sha=commit.sha,
                author_name=commit.author_name,
                author_email=commit.author_email,
                authored_at=commit.authored_at,
                subject=commit.subject,
                files=kept_files,
            )
        )
    return tuple(filtered)
