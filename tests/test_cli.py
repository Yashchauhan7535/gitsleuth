import io
import json
import os
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

import gitsleuth.cli as cli_module
from gitsleuth.cli import main
from gitsleuth.demo import temporary_demo_repository


def test_cli_demo_creates_report_and_cleans_up_temp_repo(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    created_paths: list[Path] = []

    @contextmanager
    def tracked_demo_repo() -> Iterator[Path]:
        with temporary_demo_repository() as demo_path:
            created_paths.append(demo_path)
            assert demo_path.exists()
            yield demo_path

    monkeypatch.setattr(cli_module, "temporary_demo_repository", tracked_demo_repo)

    out_html = tmp_path / "nested" / "demo_report.html"
    out_json = tmp_path / "nested" / "demo_report.json"
    stdout = io.StringIO()
    stderr = io.StringIO()
    exit_code = main(
        [
            "--demo",
            "--no-open",
            "--top",
            "5",
            "--exclude",
            "src/legacy/*",
            "--out",
            str(out_html),
            "--json",
            str(out_json),
        ],
        stdout=stdout,
        stderr=stderr,
    )

    assert exit_code == 0
    assert stderr.getvalue() == ""
    assert len(created_paths) == 1
    assert not created_paths[0].exists()
    assert out_html.exists()
    assert out_json.exists()

    output = stdout.getvalue()
    assert "gitsleuth-demo" in output
    assert "src/billing/ledger.py" in output
    assert "src/legacy/importer.py" not in output
    assert "src/schema/events.py" in output
    assert "tests/test_events.py" in output
    assert "RISK (>80%)" in output

    html_content = out_html.read_text(encoding="utf-8")
    assert "<svg " in html_content
    assert "prefers-color-scheme: dark" in html_content

    json_payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert json_payload["repo_name"] == "gitsleuth-demo"
    assert json_payload["hotspots"][0]["path"] == "src/core/engine.py"


def test_python_module_entrypoint_with_demo(tmp_path: Path) -> None:
    project_root = Path(__file__).resolve().parents[1]
    src_dir = project_root / "src"
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = (
        f"{src_dir}{os.pathsep}{existing_pythonpath}"
        if existing_pythonpath
        else str(src_dir)
    )

    out_html = tmp_path / "cli_sub_report.html"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "gitsleuth",
            "--demo",
            "--no-open",
            "--out",
            str(out_html),
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )

    assert result.returncode == 0
    assert out_html.exists()
    assert "gitsleuth :: gitsleuth-demo" in result.stdout


def test_cli_reports_helpful_error_for_non_git_directory(tmp_path: Path) -> None:
    stdout = io.StringIO()
    stderr = io.StringIO()
    exit_code = main(
        [str(tmp_path), "--no-open", "--out", str(tmp_path / "unused.html")],
        stdout=stdout,
        stderr=stderr,
    )

    assert exit_code == 1
    assert "not a git repository" in stderr.getvalue().lower()
