import ctypes
import math
import os
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

from gitsleuth.models import RepositoryAnalysis
from gitsleuth.rhythm import WEEKDAY_NAMES


@dataclass(frozen=True, slots=True)
class AnsiPalette:
    bold: str
    dim: str
    cyan: str
    green: str
    yellow: str
    red: str
    blue: str
    reset: str


def build_palette(enabled: bool) -> AnsiPalette:
    if not enabled:
        return AnsiPalette(
            bold="",
            dim="",
            cyan="",
            green="",
            yellow="",
            red="",
            blue="",
            reset="",
        )
    return AnsiPalette(
        bold="\033[1m",
        dim="\033[2m",
        cyan="\033[36m",
        green="\033[32m",
        yellow="\033[33m",
        red="\033[31m",
        blue="\033[34m",
        reset="\033[0m",
    )


def enable_windows_virtual_terminal() -> None:
    if os.name != "nt":
        return
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        return
    try:
        kernel32 = windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except (AttributeError, OSError):
        return


def should_use_color(stream: TextIO, force_color: bool | None = None) -> bool:
    if force_color is not None:
        return force_color
    if "NO_COLOR" in os.environ or os.environ.get("TERM") == "dumb":
        return False
    if not (hasattr(stream, "isatty") and stream.isatty()):
        return False
    enable_windows_virtual_terminal()
    return True


def supports_unicode(stream: TextIO) -> bool:
    encoding = getattr(stream, "encoding", None) or "utf-8"
    try:
        "░▒▓█─·".encode(encoding)
    except (UnicodeEncodeError, LookupError):
        return False
    return True


def paint(text: str, *codes: str, reset: str) -> str:
    if not reset or not codes:
        return text
    prefix = "".join(code for code in codes if code)
    if not prefix:
        return text
    return f"{prefix}{text}{reset}"


def truncate_path(path: str, max_length: int = 44) -> str:
    if len(path) <= max_length:
        return path
    return f"...{path[-(max_length - 3) :]}"


def format_table(
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    right_aligned: set[int] | None = None,
    cell_styles: dict[tuple[int, int], tuple[str, ...]] | None = None,
    palette: AnsiPalette | None = None,
    rule_char: str = "─",
) -> list[str]:
    aligned_right = right_aligned or set()
    styles = cell_styles or {}
    active_palette = palette or build_palette(False)
    widths = [len(header) for header in headers]

    for row in rows:
        for col_index, cell in enumerate(row):
            widths[col_index] = max(widths[col_index], len(cell))

    header_parts = [
        header.rjust(widths[idx]) if idx in aligned_right else header.ljust(widths[idx])
        for idx, header in enumerate(headers)
    ]
    header_line = paint(
        "  ".join(header_parts),
        active_palette.bold,
        active_palette.cyan,
        reset=active_palette.reset,
    )
    divider_line = paint(
        "  ".join(rule_char * width for width in widths),
        active_palette.dim,
        reset=active_palette.reset,
    )

    lines = [header_line, divider_line]
    for row_index, row in enumerate(rows):
        formatted_cells: list[str] = []
        for col_index, cell in enumerate(row):
            padded = (
                cell.rjust(widths[col_index])
                if col_index in aligned_right
                else cell.ljust(widths[col_index])
            )
            codes = styles.get((row_index, col_index), ())
            formatted_cells.append(paint(padded, *codes, reset=active_palette.reset))
        lines.append("  ".join(formatted_cells))
    return lines


def compute_heat_level(count: int, max_count: int) -> int:
    if count <= 0 or max_count <= 0:
        return 0
    return min(4, max(1, math.ceil((count / max_count) * 4)))


def render_section_title(title: str, palette: AnsiPalette) -> str:
    return paint(title, palette.bold, palette.blue, reset=palette.reset)


def render_summary_header(analysis: RepositoryAnalysis, palette: AnsiPalette) -> list[str]:
    title = paint(
        f"gitsleuth :: {analysis.repo_name}",
        palette.bold,
        palette.cyan,
        reset=palette.reset,
    )
    window = analysis.since or "all history"
    if analysis.first_commit_at and analysis.last_commit_at:
        span = (
            f"{analysis.first_commit_at.date().isoformat()}"
            f" .. {analysis.last_commit_at.date().isoformat()}"
        )
    else:
        span = "no commits"

    excludes = (
        f" | Excluded: {', '.join(analysis.config.exclude_patterns)}"
        if analysis.config.exclude_patterns
        else ""
    )
    meta = paint(
        f"Path: {analysis.repo_path} | Window: {window} | Span: {span}{excludes}",
        palette.dim,
        reset=palette.reset,
    )
    stats = (
        f"Commits: {analysis.total_commits}  |  "
        f"Authors: {analysis.total_authors}  |  "
        f"Files: {analysis.total_files}  |  "
        f"Churn: +{analysis.total_insertions}/-{analysis.total_deletions}  |  "
        f"Median commit: {analysis.median_commit_files:.1f} files, "
        f"{analysis.median_commit_lines:.1f} lines  |  "
        f"Risks (>80%): {analysis.bus_factor_risk_count}"
    )
    return [title, meta, stats]


def render_critical_risks_section(
    analysis: RepositoryAnalysis,
    palette: AnsiPalette,
    rule_char: str,
) -> list[str]:
    if not analysis.critical_risks:
        return []
    lines = [render_section_title("Critical Risks (High-Churn Hotspots + >80% Owner)", palette)]
    rows: list[list[str]] = []
    styles: dict[tuple[int, int], tuple[str, ...]] = {}
    for row_index, entry in enumerate(analysis.critical_risks[: analysis.top_limit]):
        rows.append(
            [
                truncate_path(entry.path),
                f"{entry.risk_index:.1f}",
                f"{entry.hotspot_score:.2f}",
                entry.top_author,
                f"{entry.top_author_share * 100:.1f}%",
                str(entry.commits),
            ]
        )
        styles[(row_index, 1)] = (palette.bold, palette.red)
    lines.extend(
        format_table(
            headers=("File", "RiskIdx", "Hotspot", "Sole Owner", "Share", "Commits"),
            rows=rows,
            right_aligned={1, 2, 4, 5},
            cell_styles=styles,
            palette=palette,
            rule_char=rule_char,
        )
    )
    return lines


def render_hotspots_section(
    analysis: RepositoryAnalysis,
    palette: AnsiPalette,
    rule_char: str,
) -> list[str]:
    lines = [render_section_title(f"Hotspots (Top {analysis.top_limit})", palette)]
    if not analysis.hotspots:
        lines.append("No file changes found in the selected commit range.")
        return lines

    rows: list[list[str]] = []
    styles: dict[tuple[int, int], tuple[str, ...]] = {}
    for rank, entry in enumerate(analysis.hotspots, start=1):
        row_index = rank - 1
        churn = f"+{entry.insertions}/-{entry.deletions} ({entry.lines_changed})"
        rows.append(
            [
                str(rank),
                truncate_path(entry.path),
                f"{entry.score:.2f}",
                str(entry.commits),
                f"{entry.weighted_commits:.2f}",
                churn,
            ]
        )
        if rank <= 3:
            styles[(row_index, 2)] = (palette.bold, palette.yellow)

    lines.extend(
        format_table(
            headers=("Rank", "File", "Score", "Commits", "Weighted", "Churn"),
            rows=rows,
            right_aligned={0, 2, 3, 4},
            cell_styles=styles,
            palette=palette,
            rule_char=rule_char,
        )
    )
    return lines


def render_bus_factor_section(
    analysis: RepositoryAnalysis,
    palette: AnsiPalette,
    rule_char: str,
) -> list[str]:
    summary_suffix = (
        f"({analysis.bus_factor_risk_count} of {len(analysis.bus_factor)} files > 80% single owner)"
    )
    lines = [render_section_title(f"Bus Factor {summary_suffix}", palette)]
    visible = analysis.bus_factor[: analysis.top_limit]
    if not visible:
        lines.append("No file ownership data available.")
        return lines

    rows: list[list[str]] = []
    styles: dict[tuple[int, int], tuple[str, ...]] = {}
    for row_index, entry in enumerate(visible):
        status = "RISK (>80%)" if entry.is_at_risk else "OK"
        rows.append(
            [
                truncate_path(entry.path),
                entry.top_author,
                f"{entry.top_author_share * 100:.1f}%",
                f"{entry.effective_authors:.2f}",
                str(entry.total_changes),
                status,
            ]
        )
        styles[(row_index, 5)] = (
            (palette.bold, palette.red) if entry.is_at_risk else (palette.green,)
        )

    lines.extend(
        format_table(
            headers=("File", "Top Author", "Share", "EffAuth", "Changes", "Status"),
            rows=rows,
            right_aligned={2, 3, 4},
            cell_styles=styles,
            palette=palette,
            rule_char=rule_char,
        )
    )
    return lines


def render_coupling_section(
    analysis: RepositoryAnalysis,
    palette: AnsiPalette,
    rule_char: str,
) -> list[str]:
    limit = analysis.config.max_files_per_commit
    lines = [render_section_title(f"Co-Change Coupling (Commits <= {limit} files)", palette)]
    if not analysis.couplings:
        lines.append("No file pairs co-changed at least twice within non-huge commits.")
        return lines

    rows: list[list[str]] = []
    styles: dict[tuple[int, int], tuple[str, ...]] = {}
    for row_index, pair in enumerate(analysis.couplings):
        rows.append(
            [
                truncate_path(pair.file_a, 30),
                truncate_path(pair.file_b, 30),
                str(pair.shared_commits),
                f"{pair.support * 100:.1f}%",
                f"{pair.confidence * 100:.1f}%",
                f"{pair.jaccard * 100:.0f}%",
                f"{pair.lift:.2f}x",
            ]
        )
        if pair.confidence >= 0.80:
            styles[(row_index, 4)] = (palette.bold, palette.yellow)

    lines.extend(
        format_table(
            headers=("File A", "File B", "Shared", "Support", "Conf", "Jaccard", "Lift"),
            rows=rows,
            right_aligned={2, 3, 4, 5, 6},
            cell_styles=styles,
            palette=palette,
            rule_char=rule_char,
        )
    )
    return lines


def render_contributors_section(
    analysis: RepositoryAnalysis,
    palette: AnsiPalette,
    rule_char: str,
) -> list[str]:
    if not analysis.contributors:
        return []
    lines = [render_section_title("Contributors", palette)]
    rows = [
        [
            entry.author,
            str(entry.commits),
            str(entry.files_touched),
            f"+{entry.insertions}/-{entry.deletions}",
            str(entry.sole_risk_files),
        ]
        for entry in analysis.contributors[: analysis.top_limit]
    ]
    lines.extend(
        format_table(
            headers=("Author", "Commits", "Files", "Churn", "Risk Files"),
            rows=rows,
            right_aligned={1, 2, 4},
            palette=palette,
            rule_char=rule_char,
        )
    )
    return lines


def render_rhythm_section(
    analysis: RepositoryAnalysis,
    palette: AnsiPalette,
    use_unicode: bool,
) -> list[str]:
    rhythm = analysis.rhythm
    lines = [render_section_title("Commit Rhythm (7x24 Local Author Time)", palette)]
    if rhythm.total_commits == 0:
        lines.append("No commits to plot.")
        return lines

    symbols = (" .", " ░", " ▒", " ▓", " █") if use_unicode else (" .", " :", " o", " O", " #")
    level_colors = (
        palette.dim,
        palette.cyan,
        palette.green,
        palette.yellow,
        palette.red,
    )

    hour_header = " ".join(f"{hour:02d}" for hour in range(24))
    lines.append(paint(f"     {hour_header}   Total", palette.dim, reset=palette.reset))

    for day_index, row in enumerate(rhythm.matrix):
        day_label = WEEKDAY_NAMES[day_index]
        cells: list[str] = []
        for count in row:
            level = compute_heat_level(count, rhythm.max_count)
            cells.append(paint(symbols[level], level_colors[level], reset=palette.reset))
        row_total = sum(row)
        lines.append(f"{day_label}  {' '.join(cells)}   {row_total:>4}")

    legend_parts = [
        paint(f"{symbols[level].strip()}={label}", level_colors[level], reset=palette.reset)
        for level, label in enumerate(("0", "low", "med", "high", "peak"))
    ]
    peak = (
        f"Peak: {rhythm.busiest_day} {rhythm.busiest_hour:02d}:00 "
        f"({rhythm.busiest_count} commits)"
    )
    lines.append(f"Legend: {'  '.join(legend_parts)}  |  {peak}")
    return lines


def render_terminal_report(
    analysis: RepositoryAnalysis,
    output_path: Path | None = None,
    json_path: Path | None = None,
    stream: TextIO | None = None,
    force_color: bool | None = None,
) -> str:
    target_stream = stream or sys.stdout
    color_enabled = should_use_color(target_stream, force_color=force_color)
    unicode_enabled = supports_unicode(target_stream)
    palette = build_palette(color_enabled)
    rule_char = "─" if unicode_enabled else "-"

    sections = [
        render_summary_header(analysis, palette),
        render_critical_risks_section(analysis, palette, rule_char),
        render_hotspots_section(analysis, palette, rule_char),
        render_bus_factor_section(analysis, palette, rule_char),
        render_coupling_section(analysis, palette, rule_char),
        render_contributors_section(analysis, palette, rule_char),
        render_rhythm_section(analysis, palette, unicode_enabled),
    ]
    non_empty_sections = [section for section in sections if section]

    output_lines: list[str] = []
    if output_path is not None:
        output_lines.append(
            paint(
                f"HTML report written to: {output_path.resolve()}",
                palette.bold,
                palette.green,
                reset=palette.reset,
            )
        )
    if json_path is not None:
        output_lines.append(
            paint(
                f"JSON report written to: {json_path.resolve()}",
                palette.bold,
                palette.green,
                reset=palette.reset,
            )
        )
    if output_lines:
        non_empty_sections.append(output_lines)

    return "\n\n".join("\n".join(section) for section in non_empty_sections) + "\n"
