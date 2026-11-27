# gitsleuth

[![CI](https://github.com/Yashchauhan7535/gitsleuth/actions/workflows/ci.yml/badge.svg)](https://github.com/Yashchauhan7535/gitsleuth/actions/workflows/ci.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab?logo=python&logoColor=white)
![Zero Runtime Dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-0d9488)
![Typing: PEP 561](https://img.shields.io/badge/typing-strict%20%7C%20PEP%20561-2563eb)
![License: MIT](https://img.shields.io/badge/license-MIT-16a34a)

**Zero-dependency Git repository forensics CLI and typed Python library.**  
`gitsleuth` mines a repository in a single `git log -z --numstat` pass to uncover code hotspots, single-owner bus factor risks, hidden co-change couplings, contributor patterns, and commit rhythms — rendering aligned ANSI terminal tables, structured JSON, and a self-contained light/dark HTML report with inline SVG charts.

![gitsleuth terminal and HTML report preview](docs/screenshot.png)

## Why gitsleuth?

- **Single-pass Git mining**: Extracts commits, line churn, binary markers, and rename pairs in one `subprocess` call using NUL-delimited (`-z`) output so filenames with spaces or Unicode never break parsing.
- **Rename-aware history**: Reconstructs rename chains chronologically so pre-rename edits unify into each file's current path.
- **Pure Python standard library**: Zero third-party runtime packages; runs cleanly on **Linux, macOS, and Windows** (including automatic `NO_COLOR` / non-TTY detection, Windows virtual terminal setup, `cp1252` ASCII fallback, and read-only `.git` temp cleanup).
- **Self-contained HTML + SVG reports**: Inline CSS (`prefers-color-scheme` light and dark themes) and inline SVG charts with native hover tooltips — zero JavaScript and zero external network requests.
- **Typed library + CLI**: Ships with PEP 561 `py.typed` metadata, frozen `slots=True` dataclasses, strict `mypy` compatibility, and `--json` export for automation.

## Run in One Line

Install and analyze any local repository:

```bash
pip install . && gitsleuth /path/to/repo
```

Run as a Python module or try the scripted synthetic demo immediately without touching any repository:

```bash
python -m gitsleuth --demo
```

Running directly from a source checkout on macOS/Linux:

```bash
PYTHONPATH=src python -m gitsleuth --demo
```

## Architecture

```mermaid
flowchart LR
    Git["git -c core.quotePath=false log -z --numstat"] --> Parser["In-Memory Commit Table"]
    Parser --> Norm["Rename Unification & Glob Excludes"]
    Norm --> Hotspots["Hotspots Analyzer"]
    Norm --> Bus["Bus Factor & HHI Analyzer"]
    Norm --> Coupling["Co-Change Coupling (<= 50 files)"]
    Norm --> Rhythm["7x24 Rhythm & Weekly Velocity"]
    Hotspots --> Risk["Critical Risk Matrix"]
    Bus --> Risk
    Hotspots --> Outputs
    Bus --> Outputs
    Coupling --> Outputs
    Rhythm --> Outputs
    Risk --> Outputs["Terminal ANSI | Self-Contained SVG HTML | JSON"]
```

## CLI Reference

| Flag | Default | Description |
| --- | --- | --- |
| `path` | `.` | Path to a local git repository (omit when using `--demo`). |
| `--since` | all history | Forwarded to `git log --since`, e.g. `"90 days ago"` or `"2025-01-01"`. |
| `--top` | `15` | Maximum entries displayed in ranked sections. |
| `--out` | `report.html` | Output path for the self-contained HTML report. |
| `--json` | disabled | Export full typed `RepositoryAnalysis` metrics as JSON to a file. |
| `--exclude` | none | Glob pattern of file paths to exclude (repeatable, e.g. `--exclude "*.lock"`). |
| `--no-renames` | off | Keep pre-rename paths separate instead of unifying across rename history. |
| `--no-open` | off | Do not automatically open the HTML report in the default browser. |
| `--demo` | off | Build a temporary multi-author synthetic git repo, analyze it, and clean up. |
| `-V`, `--version` | — | Print installed version and exit. |

## Library Usage

```python
from pathlib import Path
from gitsleuth import AnalysisConfig, analyze_repository

config = AnalysisConfig(since="180 days ago", top_limit=10, exclude_patterns=("*.lock",))
analysis = analyze_repository(Path("."), config=config)

for risk in analysis.critical_risks:
    print(risk.path, risk.top_author, f"{risk.top_author_share:.0%}", round(risk.risk_index, 1))
```

## How the Hotspot Score Works

For each file $f$, `gitsleuth` combines recency-weighted commit frequency with log-scaled line churn:

$$\text{score}(f) = W(f) \cdot \left(1 + \ln(1 + L(f))\right)$$

1. **Recency-weighted commits $W(f)$**: Each commit $c$ touching file $f$ contributes an exponential decay weight relative to the most recent commit in the analyzed window using a 90-day half-life:

   $$w(c) = 0.5^{\,\text{age\_days}(c) / 90}$$

   A commit on the latest day scores `1.0`, a commit 90 days earlier scores `0.5`, and a commit 180 days earlier scores `0.25`.
2. **Churn multiplier $1 + \ln(1 + L(f))$**: $L(f)$ is the cumulative sum of insertions and deletions for file $f$. Log scaling rewards high-churn modules while preventing a single massive generated or vendored commit from overshadowing steadily evolving core files, and preserves non-zero scores for binary or zero-line commits.
3. **Normalized index & refactor ratio**: `normalized_score` scales the top hotspot to `100.0`, while `refactor_ratio` ($\text{deletions} / L(f)$) highlights files undergoing heavy cleanup or rewrites.

## Additional Analyses

- **Bus Factor & Effective Authors**: Measures each contributor's share of changes per file, flags files where one author owns strictly over `80%`, and computes **Effective Authors** via the inverse Herfindahl-Hirschman Index ($1 / \sum s_i^2$).
- **Critical Risk Matrix**: Intersects high-churn hotspots with `>80%` single-author ownership (`risk_index = normalized_hotspot * top_author_share`) to surface the highest-priority knowledge bottlenecks.
- **Co-Change Coupling**: Computes **Support**, directional **Confidence**, **Jaccard** similarity, and **Lift** ($\text{support}(A,B) / (\text{support}(A)\,\text{support}(B))$) for file pairs changing together, ignoring huge commits touching more than 50 files.
- **Weekly Velocity & Commit Rhythm**: Aggregates weekly commit/churn buckets alongside a `7 x 24` weekday-by-hour activity heatmap in recorded author local time.

## Limitations

- **History reflects recorded commits**: Squashed, rebased, or automated formatting commits directly affect commit counts, churn, and ownership shares.
- **Merge commits**: Standard `git log --numstat` emits empty file stats for merge commits, so merges count toward commit rhythm and total commit counts without duplicating file churn.
- **Author identity resolution**: Ownership aggregates by git author name (`%aN`); commits from the same contributor under different names appear as distinct authors.
- **Co-change thresholds**: Commits touching more than 50 unique files are ignored in coupling analysis to prevent repository-wide sweeps from creating spurious pairs, and pairs require at least 2 shared commits.
- **Binary files**: Because git reports `- -` instead of line counts for binary blobs, bus factor falls back to commit touch counts when a file has zero line churn.
- **Commit rhythm clock**: Weekday and hour buckets come from the author timestamp (`%aI`) recorded in git, reflecting the committer's configured local timezone.

## Development

```bash
python -m pip install -e ".[dev]"
ruff check .
mypy src tests
pytest -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) and [LICENSE](LICENSE).
