import argparse
import sys
import webbrowser
from collections.abc import Sequence
from pathlib import Path
from typing import TextIO

from gitsleuth import __version__
from gitsleuth.analyzer import analyze_repository
from gitsleuth.demo import temporary_demo_repository
from gitsleuth.git_log import GitRepositoryError
from gitsleuth.html_report import write_html_report
from gitsleuth.models import AnalysisConfig, RepositoryAnalysis
from gitsleuth.serialization import write_json_report
from gitsleuth.terminal import render_terminal_report


def parse_positive_int(raw_value: str) -> int:
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Expected an integer, got: {raw_value}") from exc
    if value < 1:
        raise argparse.ArgumentTypeError(f"Expected a positive integer >= 1, got: {value}")
    return value


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gitsleuth",
        description=(
            "Analyze a local git repository for hotspots, bus factor, "
            "co-change coupling, and commit rhythm."
        ),
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=None,
        help="Path to the local git repository (defaults to current directory).",
    )
    parser.add_argument(
        "--since",
        default=None,
        help="Limit git log analysis to commits since date/range (e.g. '90 days ago').",
    )
    parser.add_argument(
        "--top",
        type=parse_positive_int,
        default=15,
        help="Maximum number of entries to display in ranked sections (default: 15).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("report.html"),
        help="Output path for the self-contained HTML report (default: report.html).",
    )
    parser.add_argument(
        "--json",
        type=Path,
        default=None,
        help="Optional output path to export full analysis metrics as JSON.",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=None,
        help="Glob pattern of file paths to exclude (repeatable).",
    )
    parser.add_argument(
        "--no-renames",
        action="store_true",
        help="Do not unify pre-rename commit history into destination paths.",
    )
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="Do not automatically open the generated HTML report in a browser.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Create and analyze a temporary synthetic git repository, then clean up.",
    )
    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def open_report_in_browser(report_path: Path) -> None:
    try:
        webbrowser.open(report_path.resolve().as_uri())
    except OSError:
        return


def build_analysis_config(args: argparse.Namespace) -> AnalysisConfig:
    return AnalysisConfig(
        since=args.since,
        top_limit=args.top,
        follow_renames=not args.no_renames,
        exclude_patterns=tuple(args.exclude or ()),
    )


def run_analysis_from_args(args: argparse.Namespace) -> RepositoryAnalysis:
    config = build_analysis_config(args)
    if args.demo:
        with temporary_demo_repository() as demo_path:
            return analyze_repository(
                demo_path,
                repo_name="gitsleuth-demo",
                config=config,
            )
    target_path = Path(args.path or ".")
    return analyze_repository(target_path, config=config)


def main(
    argv: Sequence[str] | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    out_stream = stdout or sys.stdout
    err_stream = stderr or sys.stderr
    parser = build_argument_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.demo and args.path is not None:
        parser.error("Do not provide a repository path together with --demo.")

    try:
        analysis = run_analysis_from_args(args)
        report_path = write_html_report(analysis, args.out)
        json_path = write_json_report(analysis, args.json) if args.json is not None else None
    except (GitRepositoryError, OSError) as exc:
        print(f"Error: {exc}", file=err_stream)
        return 1

    terminal_text = render_terminal_report(
        analysis,
        output_path=report_path,
        json_path=json_path,
        stream=out_stream,
    )
    out_stream.write(terminal_text)

    if not args.no_open:
        open_report_in_browser(report_path)

    return 0
