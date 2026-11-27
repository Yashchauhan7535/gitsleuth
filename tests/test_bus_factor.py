from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from gitsleuth.bus_factor import analyze_bus_factor
from gitsleuth.git_log import load_commit_table
from tests.repo_helpers import commit_files, init_git_repo


def test_bus_factor_flags_over_80_percent_and_respects_boundary(tmp_path: Path) -> None:
    repo = init_git_repo(tmp_path / "bus_factor_repo")
    t0 = datetime(2025, 3, 1, 9, 0, tzinfo=timezone.utc)

    commit_files(
        repo,
        {
            "solo.py": "\n".join(f"line_{i} = {i}" for i in range(10)) + "\n",
            "mostly_alice.py": "\n".join(f"a_{i} = {i}" for i in range(85)) + "\n",
            "exact_eighty.py": "\n".join(f"e_{i} = {i}" for i in range(80)) + "\n",
            "shared.py": "\n".join(f"s_{i} = {i}" for i in range(10)) + "\n",
        },
        "alice initial work",
        author_name="Alice",
        author_email="alice@example.com",
        authored_at=t0,
    )

    commit_files(
        repo,
        {
            "mostly_alice.py": (
                "\n".join(f"a_{i} = {i}" for i in range(85))
                + "\n"
                + "\n".join(f"b_{i} = {i}" for i in range(15))
                + "\n"
            ),
            "exact_eighty.py": (
                "\n".join(f"e_{i} = {i}" for i in range(80))
                + "\n"
                + "\n".join(f"b_{i} = {i}" for i in range(20))
                + "\n"
            ),
            "shared.py": (
                "\n".join(f"s_{i} = {i}" for i in range(10))
                + "\n"
                + "\n".join(f"b_{i} = {i}" for i in range(10))
                + "\n"
            ),
        },
        "bob follow-up edits",
        author_name="Bob",
        author_email="bob@example.com",
        authored_at=t0 + timedelta(days=1),
    )

    entries = {entry.path: entry for entry in analyze_bus_factor(load_commit_table(repo))}

    assert entries["solo.py"].is_at_risk is True
    assert entries["solo.py"].top_author == "Alice"
    assert entries["solo.py"].top_author_share == 1.0
    assert entries["solo.py"].effective_authors == 1.0

    assert entries["mostly_alice.py"].is_at_risk is True
    assert entries["mostly_alice.py"].top_author_share == 0.85

    assert entries["exact_eighty.py"].is_at_risk is False
    assert entries["exact_eighty.py"].top_author_share == 0.80

    assert entries["shared.py"].is_at_risk is False
    assert entries["shared.py"].top_author_share == 0.50
    assert entries["shared.py"].effective_authors == pytest.approx(2.0)


def test_bus_factor_binary_file_falls_back_to_commit_touches(tmp_path: Path) -> None:
    repo = init_git_repo(tmp_path / "binary_bus_repo")
    t0 = datetime(2025, 4, 1, 10, 0, tzinfo=timezone.utc)

    for idx in range(3):
        commit_files(
            repo,
            {"icon.bin": b"\x00\xff" + bytes([idx, idx + 1, idx + 2])},
            f"update icon {idx}",
            author_name="Alice",
            author_email="alice@example.com",
            authored_at=t0 + timedelta(hours=idx),
        )

    entries = analyze_bus_factor(load_commit_table(repo))
    assert len(entries) == 1
    assert entries[0].is_at_risk is True
    assert entries[0].total_changes == 3
    assert entries[0].top_author == "Alice"
