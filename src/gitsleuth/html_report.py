import html
from datetime import timezone
from pathlib import Path

from gitsleuth.models import RepositoryAnalysis
from gitsleuth.rhythm import WEEKDAY_NAMES
from gitsleuth.terminal import compute_heat_level, truncate_path


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def build_css() -> str:
    return """
:root {
  color-scheme: light dark;
  --bg: #f4f7fb;
  --surface: #ffffff;
  --surface-alt: #eef2f7;
  --border: #d5dde7;
  --text: #111827;
  --text-muted: #526071;
  --accent: #2563eb;
  --accent-end: #0891b2;
  --accent-soft: #dbeafe;
  --teal: #0d9488;
  --danger: #dc2626;
  --danger-soft: #fee2e2;
  --warn: #d97706;
  --warn-soft: #fef3c7;
  --ok: #15803d;
  --ok-soft: #dcfce7;
  --heat-0: #e5e9f0;
  --heat-1: #9be9a8;
  --heat-2: #40c463;
  --heat-3: #30a14e;
  --heat-4: #216e39;
  --shadow: 0 2px 8px rgba(15, 23, 42, 0.06);
}

@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0b1017;
    --surface: #131a24;
    --surface-alt: #1b2431;
    --border: #2a3545;
    --text: #e6edf3;
    --text-muted: #8b98a8;
    --accent: #58a6ff;
    --accent-end: #2dd4bf;
    --accent-soft: #1a2d45;
    --teal: #2dd4bf;
    --danger: #f87171;
    --danger-soft: #3a1d23;
    --warn: #fbbf24;
    --warn-soft: #3a2d12;
    --ok: #4ade80;
    --ok-soft: #163322;
    --heat-0: #1e2631;
    --heat-1: #0e4429;
    --heat-2: #006d32;
    --heat-3: #26a641;
    --heat-4: #39d353;
    --shadow: 0 2px 10px rgba(0, 0, 0, 0.35);
  }
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  line-height: 1.5;
}

.container {
  max-width: 1180px;
  margin: 0 auto;
  padding: 28px 20px 56px;
}

.hero {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 24px 26px;
  box-shadow: var(--shadow);
  margin-bottom: 20px;
}

.hero-top {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
}

.brand {
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: var(--accent);
}

h1 {
  margin: 4px 0 6px;
  font-size: 1.85rem;
  line-height: 1.2;
}

.meta-line {
  color: var(--text-muted);
  font-size: 0.9rem;
  word-break: break-word;
}

.nav-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.nav-pills a {
  text-decoration: none;
  color: var(--text);
  background: var(--surface-alt);
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 6px 13px;
  font-size: 0.84rem;
  font-weight: 600;
}

.nav-pills a:hover {
  border-color: var(--accent);
  color: var(--accent);
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
  gap: 14px;
  margin-bottom: 24px;
}

.kpi-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 16px 18px;
  box-shadow: var(--shadow);
}

.kpi-label {
  font-size: 0.76rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
}

.kpi-value {
  font-size: 1.65rem;
  font-weight: 700;
  margin-top: 4px;
  font-variant-numeric: tabular-nums;
}

.kpi-sub {
  margin-top: 4px;
  font-size: 0.82rem;
  color: var(--text-muted);
}

.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 22px 24px;
  box-shadow: var(--shadow);
  margin-bottom: 22px;
}

.card-alert {
  border-color: var(--danger);
}

.section-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: baseline;
  gap: 10px;
  margin-bottom: 14px;
}

.section-head h2 {
  margin: 0;
  font-size: 1.2rem;
}

.section-note {
  color: var(--text-muted);
  font-size: 0.88rem;
}

.svg-wrap {
  width: 100%;
  overflow-x: auto;
  margin-bottom: 16px;
}

svg {
  display: block;
  width: 100%;
  min-width: 640px;
  height: auto;
}

.svg-label {
  fill: var(--text);
  font-size: 12px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

.svg-muted {
  fill: var(--text-muted);
  font-size: 11.5px;
}

.svg-axis {
  stroke: var(--border);
  stroke-width: 1;
  stroke-dasharray: 3 3;
}

.table-wrap {
  width: 100%;
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.88rem;
}

th,
td {
  padding: 9px 10px;
  border-bottom: 1px solid var(--border);
  text-align: left;
  vertical-align: middle;
}

th {
  color: var(--text-muted);
  font-size: 0.76rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  background: var(--surface-alt);
}

.num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.84rem;
}

.badge {
  display: inline-block;
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 700;
}

.badge-risk {
  background: var(--danger-soft);
  color: var(--danger);
}

.badge-warn {
  background: var(--warn-soft);
  color: var(--warn);
}

.badge-ok {
  background: var(--ok-soft);
  color: var(--ok);
}

.empty-state {
  padding: 18px;
  border-radius: 10px;
  background: var(--surface-alt);
  color: var(--text-muted);
  font-size: 0.92rem;
}

footer {
  margin-top: 28px;
  text-align: center;
  color: var(--text-muted);
  font-size: 0.82rem;
}
""".strip()


def build_hotspots_svg(analysis: RepositoryAnalysis) -> str:
    entries = analysis.hotspots
    if not entries:
        return '<div class="empty-state">No file changes found in the selected range.</div>'

    row_height = 30
    top_pad = 24
    bottom_pad = 16
    chart_left = 290
    chart_width = 410
    height = top_pad + len(entries) * row_height + bottom_pad
    max_score = max(entry.score for entry in entries) or 1.0

    elements: list[str] = [
        '<defs><linearGradient id="hotspotGrad" x1="0%" y1="0%" x2="100%" y2="0%">'
        '<stop offset="0%" stop-color="var(--accent)" />'
        '<stop offset="100%" stop-color="var(--accent-end)" />'
        "</linearGradient></defs>"
    ]
    for fraction in (0.25, 0.5, 0.75, 1.0):
        grid_x = chart_left + chart_width * fraction
        elements.append(
            f'<line x1="{grid_x:.1f}" y1="{top_pad - 6}" x2="{grid_x:.1f}" '
            f'y2="{height - bottom_pad}" class="svg-axis" />'
        )
        elements.append(
            f'<text x="{grid_x:.1f}" y="14" text-anchor="middle" '
            f'class="svg-muted">{max_score * fraction:.1f}</text>'
        )

    for idx, entry in enumerate(entries):
        y = top_pad + idx * row_height
        bar_width = max(4.0, (entry.score / max_score) * chart_width)
        label = esc(truncate_path(entry.path, 36))
        full_path = esc(entry.path)
        detail = esc(f"{entry.score:.1f} ({entry.commits}c, {entry.lines_changed}L)")
        elements.append(
            f"<g>"
            f"<title>{full_path}: score {entry.score:.2f} "
            f"(index {entry.normalized_score:.0f}/100), "
            f"{entry.commits} commits, {entry.lines_changed} lines changed</title>"
            f'<text x="8" y="{y + 16}" class="svg-label">{label}</text>'
            f'<rect x="{chart_left}" y="{y + 4}" width="{chart_width}" height="18" '
            f'rx="4" fill="var(--surface-alt)" />'
            f'<rect x="{chart_left}" y="{y + 4}" width="{bar_width:.1f}" height="18" '
            f'rx="4" fill="url(#hotspotGrad)" />'
            f'<text x="{chart_left + chart_width + 10}" y="{y + 17}" '
            f'class="svg-muted">{detail}</text>'
            f"</g>"
        )

    return (
        f'<svg viewBox="0 0 880 {height}" role="img" aria-label="Hotspots horizontal bar chart">'
        f'{"".join(elements)}'
        f"</svg>"
    )


def build_bus_factor_svg(analysis: RepositoryAnalysis) -> str:
    entries = analysis.bus_factor[: analysis.top_limit]
    if not entries:
        return '<div class="empty-state">No file ownership records available.</div>'

    row_height = 30
    top_pad = 26
    bottom_pad = 16
    chart_left = 290
    chart_width = 410
    threshold_x = chart_left + chart_width * analysis.config.ownership_risk_threshold
    threshold_pct = round(analysis.config.ownership_risk_threshold * 100)
    height = top_pad + len(entries) * row_height + bottom_pad

    elements: list[str] = [
        f'<text x="{threshold_x:.1f}" y="14" text-anchor="middle" '
        f'fill="var(--danger)" font-size="11.5" font-weight="700">'
        f"{threshold_pct}% risk threshold</text>"
    ]

    for idx, entry in enumerate(entries):
        y = top_pad + idx * row_height
        owner_width = max(2.0, entry.top_author_share * chart_width)
        bar_color = "var(--danger)" if entry.is_at_risk else "var(--teal)"
        label = esc(truncate_path(entry.path, 36))
        full_path = esc(entry.path)
        owner = esc(entry.top_author)
        pct = f"{entry.top_author_share * 100:.1f}%"
        elements.append(
            f"<g>"
            f"<title>{full_path}: {owner} owns {pct} "
            f"({entry.top_author_changes}/{entry.total_changes}), "
            f"effective authors {entry.effective_authors:.2f}</title>"
            f'<text x="8" y="{y + 16}" class="svg-label">{label}</text>'
            f'<rect x="{chart_left}" y="{y + 4}" width="{chart_width}" height="18" '
            f'rx="4" fill="var(--border)" />'
            f'<rect x="{chart_left}" y="{y + 4}" width="{owner_width:.1f}" height="18" '
            f'rx="4" fill="{bar_color}" />'
            f'<text x="{chart_left + chart_width + 10}" y="{y + 17}" '
            f'class="svg-muted">{pct} {esc(truncate_path(entry.top_author, 18))}</text>'
            f"</g>"
        )

    elements.append(
        f'<line x1="{threshold_x:.1f}" y1="{top_pad - 6}" x2="{threshold_x:.1f}" '
        f'y2="{height - bottom_pad}" stroke="var(--danger)" stroke-width="1.5" '
        f'stroke-dasharray="4 3" />'
    )

    return (
        f'<svg viewBox="0 0 880 {height}" role="img" '
        f'aria-label="Bus factor ownership distribution chart">'
        f'{"".join(elements)}'
        f"</svg>"
    )


def build_coupling_svg(analysis: RepositoryAnalysis) -> str:
    pairs = analysis.couplings
    if not pairs:
        return (
            '<div class="empty-state">'
            "No file pairs met the minimum co-change threshold within commits of 50 files or fewer."
            "</div>"
        )

    row_height = 34
    top_pad = 24
    bottom_pad = 14
    chart_left = 410
    chart_width = 300
    height = top_pad + len(pairs) * row_height + bottom_pad

    elements: list[str] = [
        f'<text x="{chart_left}" y="14" class="svg-muted">0%</text>',
        f'<text x="{chart_left + chart_width / 2:.1f}" y="14" text-anchor="middle" '
        f'class="svg-muted">50% confidence</text>',
        f'<text x="{chart_left + chart_width}" y="14" text-anchor="end" '
        f'class="svg-muted">100%</text>',
    ]

    for idx, pair in enumerate(pairs):
        y = top_pad + idx * row_height
        conf_width = max(4.0, pair.confidence * chart_width)
        sup_width = max(2.0, pair.support * chart_width)
        pair_label = esc(f"{truncate_path(pair.file_a, 21)} + {truncate_path(pair.file_b, 21)}")
        full_title = esc(
            f"{pair.file_a} + {pair.file_b}: {pair.shared_commits} shared commits, "
            f"{pair.confidence * 100:.1f}% confidence, {pair.support * 100:.1f}% support, "
            f"Jaccard {pair.jaccard * 100:.1f}%, Lift {pair.lift:.2f}x"
        )
        metrics = esc(
            f"{pair.shared_commits}x | {pair.confidence * 100:.0f}% conf | "
            f"{pair.lift:.1f}x lift"
        )
        elements.append(
            f"<g>"
            f"<title>{full_title}</title>"
            f'<text x="8" y="{y + 16}" class="svg-label">{pair_label}</text>'
            f'<rect x="{chart_left}" y="{y + 4}" width="{chart_width}" height="12" '
            f'rx="3" fill="var(--surface-alt)" />'
            f'<rect x="{chart_left}" y="{y + 4}" width="{conf_width:.1f}" height="12" '
            f'rx="3" fill="var(--accent)" />'
            f'<rect x="{chart_left}" y="{y + 19}" width="{chart_width}" height="5" '
            f'rx="2" fill="var(--surface-alt)" />'
            f'<rect x="{chart_left}" y="{y + 19}" width="{sup_width:.1f}" height="5" '
            f'rx="2" fill="var(--teal)" />'
            f'<text x="{chart_left + chart_width + 10}" y="{y + 17}" '
            f'class="svg-muted">{metrics}</text>'
            f"</g>"
        )

    return (
        f'<svg viewBox="0 0 880 {height}" role="img" '
        f'aria-label="Co-change coupling confidence and support chart">'
        f'{"".join(elements)}'
        f"</svg>"
    )


def build_weekly_velocity_svg(analysis: RepositoryAnalysis) -> str:
    weeks = analysis.weekly_activity
    if not weeks:
        return '<div class="empty-state">No weekly commit activity available.</div>'

    width = 860
    height = 170
    left_pad = 44
    right_pad = 18
    top_pad = 18
    bottom_pad = 36
    plot_width = width - left_pad - right_pad
    plot_height = height - top_pad - bottom_pad
    max_commits = max(item.commits for item in weeks) or 1
    slot_width = plot_width / len(weeks)
    bar_width = max(10.0, min(42.0, slot_width * 0.68))

    elements: list[str] = [
        '<defs><linearGradient id="velGrad" x1="0%" y1="0%" x2="0%" y2="100%">'
        '<stop offset="0%" stop-color="var(--accent-end)" />'
        '<stop offset="100%" stop-color="var(--accent)" />'
        "</linearGradient></defs>",
        f'<line x1="{left_pad}" y1="{top_pad + plot_height}" '
        f'x2="{width - right_pad}" y2="{top_pad + plot_height}" class="svg-axis" />',
        f'<text x="{left_pad - 8}" y="{top_pad + 8}" text-anchor="end" '
        f'class="svg-muted">{max_commits}</text>',
        f'<text x="{left_pad - 8}" y="{top_pad + plot_height + 4}" text-anchor="end" '
        f'class="svg-muted">0</text>',
    ]

    for idx, week in enumerate(weeks):
        bar_height = max(4.0, (week.commits / max_commits) * plot_height)
        x = left_pad + idx * slot_width + (slot_width - bar_width) / 2
        y = top_pad + plot_height - bar_height
        label_x = x + bar_width / 2
        short_date = esc(week.week_start[5:])
        title = esc(
            f"Week of {week.week_start}: {week.commits} commits, {week.lines_changed} lines changed"
        )
        elements.append(
            f"<g>"
            f"<title>{title}</title>"
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width:.1f}" '
            f'height="{bar_height:.1f}" rx="4" fill="url(#velGrad)" />'
            f'<text x="{label_x:.1f}" y="{y - 5:.1f}" text-anchor="middle" '
            f'class="svg-muted">{week.commits}</text>'
            f'<text x="{label_x:.1f}" y="{height - 12}" text-anchor="middle" '
            f'class="svg-muted">{short_date}</text>'
            f"</g>"
        )

    return (
        f'<svg viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="Weekly commit velocity chart">'
        f'{"".join(elements)}'
        f"</svg>"
    )


def build_rhythm_svg(analysis: RepositoryAnalysis) -> str:
    rhythm = analysis.rhythm
    if rhythm.total_commits == 0:
        return '<div class="empty-state">No commits available for rhythm heatmap.</div>'

    x_start = 66
    y_start = 32
    cell_size = 24
    cell_step = 29
    width = 860
    height = y_start + 7 * cell_step + 44

    elements: list[str] = []
    for hour in range(24):
        hx = x_start + hour * cell_step + cell_size / 2
        elements.append(
            f'<text x="{hx:.1f}" y="20" text-anchor="middle" '
            f'class="svg-muted">{hour:02d}</text>'
        )

    for day_idx, row in enumerate(rhythm.matrix):
        y = y_start + day_idx * cell_step
        day_name = WEEKDAY_NAMES[day_idx]
        elements.append(f'<text x="8" y="{y + 17}" class="svg-label">{day_name}</text>')
        for hour, count in enumerate(row):
            x = x_start + hour * cell_step
            level = compute_heat_level(count, rhythm.max_count)
            stroke = (
                ' stroke="var(--text)" stroke-width="1.5"'
                if count > 0 and count == rhythm.max_count
                else ""
            )
            title = esc(f"{day_name} {hour:02d}:00 - {count} commit(s)")
            elements.append(
                f'<rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" '
                f'rx="4" fill="var(--heat-{level})"{stroke}><title>{title}</title></rect>'
            )
        row_total = sum(row)
        elements.append(
            f'<text x="{x_start + 24 * cell_step + 14}" y="{y + 17}" '
            f'class="svg-muted">{row_total}</text>'
        )

    legend_y = y_start + 7 * cell_step + 16
    elements.append(f'<text x="66" y="{legend_y + 13}" class="svg-muted">Less</text>')
    for level in range(5):
        lx = 100 + level * 22
        elements.append(
            f'<rect x="{lx}" y="{legend_y}" width="16" height="16" rx="3" '
            f'fill="var(--heat-{level})" />'
        )
    elements.append(f'<text x="216" y="{legend_y + 13}" class="svg-muted">More</text>')
    peak_text = esc(
        f"Peak: {rhythm.busiest_day} {rhythm.busiest_hour:02d}:00 ({rhythm.busiest_count} commits)"
    )
    elements.append(
        f'<text x="760" y="{legend_y + 13}" text-anchor="end" class="svg-muted">{peak_text}</text>'
    )

    return (
        f'<svg viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="Commit rhythm 7 by 24 weekday by hour heatmap">'
        f'{"".join(elements)}'
        f"</svg>"
    )


def build_critical_risks_section(analysis: RepositoryAnalysis) -> str:
    if not analysis.critical_risks:
        return ""
    rows = "".join(
        f"<tr>"
        f'<td class="mono">{esc(entry.path)}</td>'
        f'<td class="num"><span class="badge badge-risk">{entry.risk_index:.1f}</span></td>'
        f'<td class="num">{entry.hotspot_score:.2f}</td>'
        f"<td>{esc(entry.top_author)}</td>"
        f'<td class="num">{entry.top_author_share * 100:.1f}%</td>'
        f'<td class="num">{entry.commits}</td>'
        f'<td class="num">{entry.lines_changed}</td>'
        f"</tr>"
        for entry in analysis.critical_risks[: analysis.top_limit]
    )
    return (
        '<section id="critical-risks" class="card card-alert">'
        '<div class="section-head">'
        "<h2>Critical Risk Matrix</h2>"
        '<span class="section-note">'
        "High-churn hotspots paired with &gt;80% single-author knowledge concentration"
        "</span>"
        "</div>"
        '<div class="table-wrap"><table><thead><tr>'
        '<th>File</th><th class="num">Risk Index</th><th class="num">Hotspot Score</th>'
        '<th>Sole Owner</th><th class="num">Share</th><th class="num">Commits</th>'
        '<th class="num">Lines Changed</th>'
        f"</tr></thead><tbody>{rows}</tbody></table></div>"
        "</section>"
    )


def build_hotspots_table(analysis: RepositoryAnalysis) -> str:
    if not analysis.hotspots:
        return ""
    rows = "".join(
        f"<tr>"
        f'<td class="num">{idx}</td>'
        f'<td class="mono">{esc(entry.path)}</td>'
        f'<td class="num">{entry.score:.2f}</td>'
        f'<td class="num">{entry.normalized_score:.0f}</td>'
        f'<td class="num">{entry.commits}</td>'
        f'<td class="num">{entry.weighted_commits:.2f}</td>'
        f'<td class="num">+{entry.insertions} / -{entry.deletions}</td>'
        f'<td class="num">{entry.refactor_ratio * 100:.0f}%</td>'
        f'<td class="num">{esc(entry.last_changed.date().isoformat())}</td>'
        f"</tr>"
        for idx, entry in enumerate(analysis.hotspots, start=1)
    )
    return (
        '<div class="table-wrap"><table><thead><tr>'
        '<th class="num">Rank</th><th>File</th><th class="num">Score</th>'
        '<th class="num">Index</th><th class="num">Commits</th>'
        '<th class="num">Weighted</th><th class="num">Churn</th>'
        '<th class="num">Refactor</th><th class="num">Last Changed</th>'
        f"</tr></thead><tbody>{rows}</tbody></table></div>"
    )


def build_bus_factor_table(analysis: RepositoryAnalysis) -> str:
    entries = analysis.bus_factor[: analysis.top_limit]
    if not entries:
        return ""
    rows_list: list[str] = []
    for entry in entries:
        badge_cls = "badge-risk" if entry.is_at_risk else "badge-ok"
        badge_label = "AT RISK" if entry.is_at_risk else "HEALTHY"
        rows_list.append(
            f"<tr>"
            f'<td class="mono">{esc(entry.path)}</td>'
            f"<td>{esc(entry.top_author)}</td>"
            f'<td class="num">{entry.top_author_share * 100:.1f}%</td>'
            f'<td class="num">{entry.effective_authors:.2f}</td>'
            f'<td class="num">{entry.author_count}</td>'
            f'<td class="num">{entry.total_changes}</td>'
            f'<td><span class="badge {badge_cls}">{badge_label}</span></td>'
            f"</tr>"
        )
    return (
        '<div class="table-wrap"><table><thead><tr>'
        '<th>File</th><th>Top Author</th><th class="num">Share</th>'
        '<th class="num">Eff. Authors</th><th class="num">Authors</th>'
        '<th class="num">Changes</th><th>Status</th>'
        f'</tr></thead><tbody>{"".join(rows_list)}</tbody></table></div>'
    )


def build_coupling_table(analysis: RepositoryAnalysis) -> str:
    if not analysis.couplings:
        return ""
    rows = "".join(
        f"<tr>"
        f'<td class="mono">{esc(pair.file_a)}</td>'
        f'<td class="mono">{esc(pair.file_b)}</td>'
        f'<td class="num">{pair.shared_commits}</td>'
        f'<td class="num">{pair.support * 100:.1f}%</td>'
        f'<td class="num">{pair.confidence * 100:.1f}%</td>'
        f'<td class="num">{pair.jaccard * 100:.1f}%</td>'
        f'<td class="num">{pair.lift:.2f}x</td>'
        f'<td class="num">{pair.confidence_a_to_b * 100:.0f}% / '
        f"{pair.confidence_b_to_a * 100:.0f}%</td>"
        f"</tr>"
        for pair in analysis.couplings
    )
    return (
        '<div class="table-wrap"><table><thead><tr>'
        '<th>File A</th><th>File B</th><th class="num">Shared</th>'
        '<th class="num">Support</th><th class="num">Confidence</th>'
        '<th class="num">Jaccard</th><th class="num">Lift</th>'
        '<th class="num">A-&gt;B / B-&gt;A</th>'
        f"</tr></thead><tbody>{rows}</tbody></table></div>"
    )


def build_contributors_table(analysis: RepositoryAnalysis) -> str:
    if not analysis.contributors:
        return '<div class="empty-state">No contributor records available.</div>'
    rows = "".join(
        f"<tr>"
        f"<td>{esc(entry.author)}</td>"
        f'<td class="num">{entry.commits}</td>'
        f'<td class="num">{entry.files_touched}</td>'
        f'<td class="num">+{entry.insertions}</td>'
        f'<td class="num">-{entry.deletions}</td>'
        f'<td class="num">{entry.sole_risk_files}</td>'
        f"</tr>"
        for entry in analysis.contributors[: analysis.top_limit]
    )
    return (
        '<div class="table-wrap"><table><thead><tr>'
        '<th>Author</th><th class="num">Commits</th><th class="num">Files</th>'
        '<th class="num">Insertions</th><th class="num">Deletions</th>'
        '<th class="num">Sole-Owner Risks</th>'
        f"</tr></thead><tbody>{rows}</tbody></table></div>"
    )


def render_html_report(analysis: RepositoryAnalysis) -> str:
    window = analysis.since or "All history"
    if analysis.first_commit_at and analysis.last_commit_at:
        span = (
            f"{analysis.first_commit_at.date().isoformat()} "
            f"to {analysis.last_commit_at.date().isoformat()}"
        )
    else:
        span = "No commits"

    top_hotspot = analysis.hotspots[0].path if analysis.hotspots else "None"
    peak_slot = (
        f"{analysis.rhythm.busiest_day} {analysis.rhythm.busiest_hour:02d}:00"
        if analysis.rhythm.total_commits
        else "None"
    )
    generated_at = esc(
        analysis.analyzed_at.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    )
    critical_pill = (
        f'<a href="#critical-risks">Critical Risks ({len(analysis.critical_risks)})</a>'
        if analysis.critical_risks
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>gitsleuth report - {esc(analysis.repo_name)}</title>
<style>
{build_css()}
</style>
</head>
<body>
<div class="container">
  <header class="hero">
    <div class="hero-top">
      <div>
        <div class="brand">gitsleuth repository forensics</div>
        <h1>{esc(analysis.repo_name)}</h1>
        <div class="meta-line">
          Path: <span class="mono">{esc(analysis.repo_path)}</span>
          &middot; Window: {esc(window)}
          &middot; Span: {esc(span)}
        </div>
      </div>
      <nav class="nav-pills" aria-label="Report sections">
        {critical_pill}
        <a href="#hotspots">Hotspots ({len(analysis.hotspots)})</a>
        <a href="#bus-factor">Bus Factor ({analysis.bus_factor_risk_count})</a>
        <a href="#coupling">Coupling ({len(analysis.couplings)})</a>
        <a href="#rhythm">Activity &amp; Rhythm</a>
        <a href="#contributors">Contributors ({len(analysis.contributors)})</a>
      </nav>
    </div>
  </header>

  <section class="kpi-grid" aria-label="Summary metrics">
    <div class="kpi-card">
      <div class="kpi-label">Commits Analyzed</div>
      <div class="kpi-value">{analysis.total_commits}</div>
      <div class="kpi-sub">Median {analysis.median_commit_files:.1f} files / commit</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Total Churn</div>
      <div class="kpi-value">+{analysis.total_insertions} / -{analysis.total_deletions}</div>
      <div class="kpi-sub">
        {analysis.total_files} files across {analysis.total_authors} authors
      </div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Bus Factor Risks</div>
      <div class="kpi-value">{analysis.bus_factor_risk_count}</div>
      <div class="kpi-sub">Files with &gt;80% single-owner share</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Top Hotspot</div>
      <div class="kpi-value">{esc(truncate_path(top_hotspot, 22))}</div>
      <div class="kpi-sub">Peak rhythm: {esc(peak_slot)}</div>
    </div>
  </section>

  {build_critical_risks_section(analysis)}

  <section id="hotspots" class="card">
    <div class="section-head">
      <h2>Hotspots (Top {analysis.top_limit})</h2>
      <span class="section-note">
        Recency-weighted commits (90-day half-life) combined with log-scaled churn
      </span>
    </div>
    <div class="svg-wrap">{build_hotspots_svg(analysis)}</div>
    {build_hotspots_table(analysis)}
  </section>

  <section id="bus-factor" class="card">
    <div class="section-head">
      <h2>Bus Factor</h2>
      <span class="section-note">
        {analysis.bus_factor_risk_count} of {len(analysis.bus_factor)} files exceed 80% ownership
      </span>
    </div>
    <div class="svg-wrap">{build_bus_factor_svg(analysis)}</div>
    {build_bus_factor_table(analysis)}
  </section>

  <section id="coupling" class="card">
    <div class="section-head">
      <h2>Co-Change Coupling</h2>
      <span class="section-note">
        Commits with &gt;50 files ignored; ranked by shared commits, confidence, and lift
      </span>
    </div>
    <div class="svg-wrap">{build_coupling_svg(analysis)}</div>
    {build_coupling_table(analysis)}
  </section>

  <section id="rhythm" class="card">
    <div class="section-head">
      <h2>Weekly Velocity &amp; Commit Rhythm</h2>
      <span class="section-note">Weekly commit trend and 7 x 24 local author time heatmap</span>
    </div>
    <div class="svg-wrap">{build_weekly_velocity_svg(analysis)}</div>
    <div class="svg-wrap">{build_rhythm_svg(analysis)}</div>
  </section>

  <section id="contributors" class="card">
    <div class="section-head">
      <h2>Contributors</h2>
      <span class="section-note">Per-author commits, churn, and sole-owner risk count</span>
    </div>
    {build_contributors_table(analysis)}
  </section>

  <footer>
    Generated by gitsleuth on {generated_at}
  </footer>
</div>
</body>
</html>
"""


def write_html_report(analysis: RepositoryAnalysis, output_path: Path) -> Path:
    resolved = output_path.resolve()
    resolved.parent.mkdir(parents=True, exist_ok=True)
    resolved.write_text(render_html_report(analysis), encoding="utf-8")
    return resolved
