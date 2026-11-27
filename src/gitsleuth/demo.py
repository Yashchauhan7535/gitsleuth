import os
import shutil
import stat
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from gitsleuth.git_log import GitRepositoryError


@dataclass(frozen=True, slots=True)
class ScriptedCommit:
    author_name: str
    author_email: str
    days_ago: int
    hour: int
    message: str
    files: dict[str, str]
    renames: tuple[tuple[str, str], ...] = field(default=())


def handle_remove_readonly(
    func: Callable[[str], None],
    target: str,
    _exc_info: object,
) -> None:
    os.chmod(target, stat.S_IWRITE)
    func(target)


def remove_directory_tree(path: Path) -> None:
    if not path.exists():
        return
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=handle_remove_readonly)
    else:
        shutil.rmtree(path, onerror=handle_remove_readonly)


def build_demo_script() -> tuple[ScriptedCommit, ...]:
    maya = ("Maya Lin", "maya@demo.local")
    liam = ("Liam Patel", "liam@demo.local")
    sofia = ("Sofia Novak", "sofia@demo.local")
    noah = ("Noah Kim", "noah@demo.local")

    return (
        ScriptedCommit(
            *maya,
            40,
            10,
            "feat: bootstrap core processor and legacy importer",
            {
                "src/core/processor.py": "\n".join(
                    [f"def step_{idx}():\n    return {idx}" for idx in range(1, 16)]
                )
                + "\n",
                "src/legacy/importer.py": "\n".join(
                    [f"FIELD_{idx} = {idx}" for idx in range(1, 35)]
                )
                + "\n",
                "src/cli/runner.py": "def run_cli():\n    return 0\n",
            },
        ),
        ScriptedCommit(
            *liam,
            35,
            14,
            "feat: define initial event schema and tests",
            {
                "src/schema/events.py": "EVENT_VERSION = 1\nEVENTS = ['created']\n",
                "tests/test_events.py": "def test_v1():\n    assert 'created'\n",
                "src/api/handlers.py": "def health():\n    return {'ok': True}\n",
            },
        ),
        ScriptedCommit(
            *maya,
            31,
            11,
            "feat: create isolated billing ledger module",
            {
                "src/billing/ledger.py": "\n".join(
                    [f"LEDGER_RULE_{idx} = {idx * 10}" for idx in range(1, 26)]
                )
                + "\n",
            },
        ),
        ScriptedCommit(
            *sofia,
            28,
            15,
            "refactor: promote processor to core engine and update schema",
            {
                "src/schema/events.py": "EVENT_VERSION = 2\nEVENTS = ['created', 'updated']\n",
                "tests/test_events.py": (
                    "def test_v2():\n    assert 'created' and 'updated'\n"
                ),
                "src/core/engine.py": "\n".join(
                    [f"def step_{idx}():\n    return {idx * 2}" for idx in range(1, 20)]
                )
                + "\n",
            },
            renames=(("src/core/processor.py", "src/core/engine.py"),),
        ),
        ScriptedCommit(
            *noah,
            24,
            16,
            "refactor: extend cli runner and api handlers",
            {
                "src/cli/runner.py": (
                    "def run_cli(args=None):\n    return 0 if args is None else 1\n"
                ),
                "src/api/handlers.py": (
                    "def health():\n    return {'ok': True}\n\n"
                    "def metrics():\n    return {'up': 1}\n"
                ),
            },
        ),
        ScriptedCommit(
            *maya,
            20,
            10,
            "feat: add reconciliation rules to billing ledger",
            {
                "src/billing/ledger.py": "\n".join(
                    [f"LEDGER_RULE_{idx} = {idx * 12}" for idx in range(1, 34)]
                )
                + "\n",
            },
        ),
        ScriptedCommit(
            *liam,
            17,
            11,
            "feat: add archived event and test coverage",
            {
                "src/schema/events.py": (
                    "EVENT_VERSION = 3\nEVENTS = ['created', 'updated', 'archived']\n"
                ),
                "tests/test_events.py": (
                    "def test_v3():\n    assert len(['created', 'updated', 'archived']) == 3\n"
                ),
            },
        ),
        ScriptedCommit(
            *sofia,
            14,
            14,
            "perf: optimize core engine pipeline",
            {
                "src/core/engine.py": "\n".join(
                    [f"def step_{idx}():\n    return {idx * 3}" for idx in range(1, 28)]
                )
                + "\n",
                "src/legacy/importer.py": "\n".join(
                    [f"FIELD_{idx} = {idx}" for idx in range(1, 36)]
                )
                + "\n",
            },
        ),
        ScriptedCommit(
            *noah,
            11,
            19,
            "feat: add deleted event and corresponding tests",
            {
                "src/schema/events.py": (
                    "EVENT_VERSION = 4\n"
                    "EVENTS = ['created', 'updated', 'archived', 'deleted']\n"
                ),
                "tests/test_events.py": "def test_v4():\n    assert 'deleted'\n",
                "src/cli/runner.py": (
                    "def run_cli(args=None):\n    return 0 if not args else len(args)\n"
                ),
            },
        ),
        ScriptedCommit(
            *maya,
            8,
            10,
            "fix: harden ledger rounding checks",
            {
                "src/billing/ledger.py": "\n".join(
                    [f"LEDGER_RULE_{idx} = {idx * 15}" for idx in range(1, 40)]
                )
                + "\n",
                "src/core/engine.py": "\n".join(
                    [f"def step_{idx}():\n    return {idx * 4}" for idx in range(1, 32)]
                )
                + "\n",
            },
        ),
        ScriptedCommit(
            *liam,
            5,
            14,
            "feat: add retried event and schema test",
            {
                "src/schema/events.py": (
                    "EVENT_VERSION = 5\n"
                    "EVENTS = ['created', 'updated', 'archived', 'deleted', 'retried']\n"
                ),
                "tests/test_events.py": "def test_v5():\n    assert 'retried'\n",
                "src/core/engine.py": "\n".join(
                    [f"def step_{idx}():\n    return {idx * 5}" for idx in range(1, 36)]
                )
                + "\n",
            },
        ),
        ScriptedCommit(
            *sofia,
            3,
            15,
            "feat: support batch processing in engine and api",
            {
                "src/core/engine.py": "\n".join(
                    [f"def step_{idx}():\n    return {idx * 6}" for idx in range(1, 42)]
                )
                + "\n",
                "src/api/handlers.py": (
                    "def health():\n    return {'ok': True}\n\n"
                    "def metrics():\n    return {'up': 2}\n\n"
                    "def batch():\n    return {'queued': 10}\n"
                ),
            },
        ),
        ScriptedCommit(
            *noah,
            1,
            14,
            "feat: finalize event schema v6 and test suite",
            {
                "src/schema/events.py": (
                    "EVENT_VERSION = 6\n"
                    "EVENTS = ['created', 'updated', 'archived', 'deleted', 'retried', 'done']\n"
                ),
                "tests/test_events.py": "def test_v6():\n    assert 'done'\n",
                "src/core/engine.py": "\n".join(
                    [f"def step_{idx}():\n    return {idx * 7}" for idx in range(1, 46)]
                )
                + "\n",
            },
        ),
        ScriptedCommit(
            *maya,
            0,
            11,
            "fix: audit billing ledger invariants",
            {
                "src/billing/ledger.py": "\n".join(
                    [f"LEDGER_RULE_{idx} = {idx * 20}" for idx in range(1, 45)]
                )
                + "\n",
            },
        ),
    )


def run_git(repo_path: Path, args: list[str], env: dict[str, str] | None = None) -> None:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=repo_path,
            env=env,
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
    if result.returncode != 0:
        detail = result.stderr.strip() or f"git {' '.join(args)} failed"
        raise GitRepositoryError(f"Failed to prepare demo repository: {detail}")


def populate_demo_repository(repo_path: Path) -> None:
    run_git(repo_path, ["init"])
    run_git(repo_path, ["config", "user.name", "Demo Bot"])
    run_git(repo_path, ["config", "user.email", "demo@demo.local"])

    anchor = (datetime.now(timezone.utc) - timedelta(days=1)).replace(
        hour=0,
        minute=15,
        second=0,
        microsecond=0,
    )
    base_env = os.environ.copy()

    for commit in build_demo_script():
        for old_path, new_path in commit.renames:
            destination = repo_path / new_path
            destination.parent.mkdir(parents=True, exist_ok=True)
            run_git(repo_path, ["mv", old_path, new_path])

        for relative_path, content in commit.files.items():
            file_path = repo_path / relative_path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding="utf-8")

        run_git(repo_path, ["add", "--all"])
        commit_dt = anchor - timedelta(days=commit.days_ago) + timedelta(hours=commit.hour)
        iso_date = commit_dt.isoformat()
        commit_env = {
            **base_env,
            "GIT_AUTHOR_NAME": commit.author_name,
            "GIT_AUTHOR_EMAIL": commit.author_email,
            "GIT_AUTHOR_DATE": iso_date,
            "GIT_COMMITTER_NAME": commit.author_name,
            "GIT_COMMITTER_EMAIL": commit.author_email,
            "GIT_COMMITTER_DATE": iso_date,
        }
        run_git(repo_path, ["commit", "-m", commit.message], env=commit_env)


@contextmanager
def temporary_demo_repository() -> Iterator[Path]:
    temp_dir = Path(tempfile.mkdtemp(prefix="gitsleuth-demo-"))
    try:
        populate_demo_repository(temp_dir)
        yield temp_dir
    finally:
        remove_directory_tree(temp_dir)
