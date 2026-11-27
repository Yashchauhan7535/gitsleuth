# gitsleuth

Zero-dependency Python 3.10+ CLI that mines a local git repository in a single `git log --numstat` pass and outputs an aligned terminal summary plus a self-contained HTML report with inline SVG charts.

## Run in One Line

Install and analyze any local repository on macOS, Linux, or Windows:

```bash
pip install . && gitsleuth /path/to/repo
```

Or run as a module (`python -m gitsleuth <path>`) or try the built-in synthetic demo immediately:

```bash
python -m gitsleuth --demo
```

Running directly from a source checkout without installing:

```bash
PYTHONPATH=src python -m gitsleuth --demo
```

### CLI Flags

| Flag | Default | Description |
| --- | --- | --- |
| `path` | `.` | Path to a local git repository (omit when passing `--demo`). |
| `--since` | all history | Forwarded to `git log --since`, e.g. `"90 days ago"` or `"2025-01-01"`. |
| `--top` | `15` | Maximum rows shown in ranked sections. |
| `--out` | `report.html` | Output path for the self-contained HTML report. |
| `--no-open` | off | Skip opening the generated HTML report in your default browser. |
| `--demo` | off | Generate a scripted temporary repo with multiple authors, analyze it, and clean up. |

## Screenshot

> Screenshot placeholder: add a capture of the terminal summary and the light/dark HTML report here (`docs/screenshot.png`).

![gitsleuth terminal and HTML report preview](docs/screenshot.png)

## What It Analyzes

- **Hotspots**: Finds frequently and recently edited files with high line churn.
- **Bus Factor**: Computes each author's share of changes per file and flags files where one author owns over 80%.
- **Co-Change Coupling**: Detects pairs of files modified together in commits of 50 files or fewer, reporting `support` and `confidence`.
- **Commit Rhythm**: Plots a `7 x 24` weekday-by-hour activity heatmap in each commit's recorded author local time.

## How the Hotspot Score Works

For each file $f$, `gitsleuth` combines recency-weighted commit frequency with log-scaled line churn:

$$\text{score}(f) = W(f) \cdot \left(1 + \ln(1 + L(f))\right)$$

1. **Recency-weighted commits $W(f)$**: Each commit $c$ touching file $f$ contributes an exponential decay weight relative to the latest commit in the analyzed range, using a 90-day half-life:

   $$w(c) = 0.5^{\,\text{age\_days}(c) / 90}$$

   A commit on the newest day scores `1.0`, a commit 90 days earlier scores `0.5`, and a commit 180 days earlier scores `0.25`.
2. **Churn multiplier $1 + \ln(1 + L(f))$**: $L(f)$ is the sum of insertions and deletions for file $f$. Scaling with $\ln(1 + L(f))$ rewards files with larger edits while preventing a single massive generated or vendored commit from eclipsing active core modules, and keeps binary or zero-line commits non-zero.

## Limitations

- **History reflects recorded commits**: Squashed, rebased, or automated formatting commits directly affect commit counts, churn, and ownership shares.
- **Merge commits**: Standard `git log --numstat` emits empty file stats for merge commits, so merges count toward commit rhythm and total commit counts without duplicating file churn.
- **Rename continuity**: Detected renames record the target path for that commit (`-z --numstat`), while earlier edits under a previous name remain under the earlier path.
- **Author identity resolution**: Bus factor aggregates by git author name (`%aN`); commits from the same person under different names are treated as distinct authors.
- **Co-change thresholds**: Commits touching more than 50 unique files are ignored in coupling analysis to filter out repository-wide sweeps, and pairs require at least 2 shared commits.
- **Binary files**: Because git reports `- -` instead of line counts for binary blobs, bus factor falls back to commit touch counts when a file has zero line churn.
- **Commit rhythm clock**: Weekday and hour buckets come from the author timestamp (`%aI`) recorded in git, so inaccurate machine clocks or non-local CI offsets appear as recorded.

## Development

```bash
pip install -e ".[dev]"
ruff check .
pytest
```
