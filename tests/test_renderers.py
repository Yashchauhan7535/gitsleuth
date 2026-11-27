import io
from datetime import datetime, timezone
from pathlib import Path

from gitsleuth.analyzer import analyze_commits, analyze_repository
from gitsleuth.html_report import render_html_report
from gitsleuth.models import CommitRecord, FileChange
from gitsleuth.terminal import render_terminal_report
from tests.repo_helpers import commit_files, init_git_repo


class Cp1252Buffer(io.StringIO):
    @property
    def encoding(self) -> str:
        return "cp1252"


def test_terminal_disables_ansi_when_not_tty(tmp_path: Path) -> None:
    repo = init_git_repo(tmp_path / "term_repo")
    commit_files(
        repo,
        {"main.py": "print('hi')\n"},
        "init",
        authored_at=datetime(2025, 6, 1, 12, 0, tzinfo=timezone.utc),
    )
    analysis = analyze_repository(repo)

    plain = render_terminal_report(analysis, stream=io.StringIO())
    assert "\033[" not in plain
    assert "Hotspots" in plain
    assert "Bus Factor" in plain
    assert "Commit Rhythm" in plain

    colored = render_terminal_report(analysis, stream=io.StringIO(), force_color=True)
    assert "\033[" in colored

    cp1252_stream = Cp1252Buffer()
    ascii_output = render_terminal_report(analysis, stream=cp1252_stream)
    ascii_output.encode("cp1252")


def test_html_report_is_self_contained_and_escapes_untrusted_text(tmp_path: Path) -> None:
    repo = init_git_repo(tmp_path / "html_repo")
    t0 = datetime(2025, 6, 2, 10, 0, tzinfo=timezone.utc)
    commit_files(
        repo,
        {"a.py": "x = 1\n", "b.py": "y = 2\n"},
        "first",
        author_name="Alice & Bob",
        author_email="alice@example.com",
        authored_at=t0,
    )

    repo_analysis = analyze_repository(repo)
    assert "Alice &amp; Bob" in render_html_report(repo_analysis)

    synthetic_commits = (
        CommitRecord(
            sha="1" * 40,
            author_name="<script>alert(1)</script>",
            author_email="xss@example.com",
            authored_at=t0,
            subject="xss",
            files=(
                FileChange(path="<img src=x onerror=alert(1)>.py", insertions=5, deletions=0),
                FileChange(path="b.py", insertions=2, deletions=0),
            ),
        ),
        CommitRecord(
            sha="2" * 40,
            author_name="<script>alert(1)</script>",
            author_email="xss@example.com",
            authored_at=t0,
            subject="xss2",
            files=(
                FileChange(path="<img src=x onerror=alert(1)>.py", insertions=3, deletions=1),
                FileChange(path="b.py", insertions=1, deletions=1),
            ),
        ),
    )
    analysis = analyze_commits(synthetic_commits, repo_path=repo, repo_name="<repo>")
    html_text = render_html_report(analysis)

    assert html_text.startswith("<!DOCTYPE html>")
    assert "prefers-color-scheme: dark" in html_text
    assert "<style>" in html_text
    assert "<svg " in html_text
    assert "<script" not in html_text.lower()
    assert "http://" not in html_text
    assert "https://" not in html_text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_text
    assert "&lt;img src=x onerror=alert(1)&gt;.py" in html_text
    assert "&lt;repo&gt;" in html_text
