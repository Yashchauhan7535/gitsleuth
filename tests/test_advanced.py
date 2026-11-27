import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from gitsleuth.analyzer import analyze_repository
from gitsleuth.models import AnalysisConfig
from gitsleuth.serialization import render_json_report
from tests.repo_helpers import commit_files, init_git_repo, rename_file


def test_advanced_pipeline_renames_excludes_risks_and_json(tmp_path: Path) -> None:
    repo = init_git_repo(tmp_path / "advanced_repo")
    t0 = datetime(2025, 7, 1, 10, 0, tzinfo=timezone.utc)

    commit_files(
        repo,
        {
            "old_core.py": "\n".join(f"x_{i} = {i}" for i in range(15)) + "\n",
            "poetry.lock": "lock = 1\n",
        },
        "init core and lock",
        author_name="Maya",
        author_email="maya@example.com",
        authored_at=t0,
    )
    rename_file(
        repo,
        "old_core.py",
        "core.py",
        "refactor: rename core",
        author_name="Maya",
        author_email="maya@example.com",
        authored_at=t0 + timedelta(days=7),
    )
    commit_files(
        repo,
        {
            "core.py": "\n".join(f"x_{i} = {i * 2}" for i in range(25)) + "\n",
            "poetry.lock": "lock = 2\n",
        },
        "expand core",
        author_name="Maya",
        author_email="maya@example.com",
        authored_at=t0 + timedelta(days=14),
    )

    config = AnalysisConfig(exclude_patterns=("*.lock",), follow_renames=True)
    analysis = analyze_repository(repo, config=config)

    assert analysis.total_files == 1
    assert analysis.hotspots[0].path == "core.py"
    assert analysis.hotspots[0].commits == 3
    assert len(analysis.critical_risks) == 1
    assert analysis.critical_risks[0].path == "core.py"
    assert analysis.contributors[0].author == "Maya"
    assert analysis.contributors[0].sole_risk_files == 1
    assert len(analysis.weekly_activity) == 3

    parsed = json.loads(render_json_report(analysis))
    assert parsed["repo_name"] == "advanced_repo"
    assert parsed["hotspots"][0]["path"] == "core.py"
    assert parsed["critical_risks"][0]["top_author"] == "Maya"
