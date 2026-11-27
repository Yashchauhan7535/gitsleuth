from collections import defaultdict
from collections.abc import Sequence
from datetime import timedelta

from gitsleuth.models import CommitRecord, CommitRhythm, WeeklyActivity

WEEKDAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def analyze_commit_rhythm(commits: Sequence[CommitRecord]) -> CommitRhythm:
    grid = [[0] * 24 for _ in range(7)]
    for commit in commits:
        weekday = commit.authored_at.weekday()
        hour = commit.authored_at.hour
        grid[weekday][hour] += 1

    max_count = 0
    busiest_day = WEEKDAY_NAMES[0]
    busiest_hour = 0

    for day_index, row in enumerate(grid):
        for hour, count in enumerate(row):
            if count > max_count:
                max_count = count
                busiest_day = WEEKDAY_NAMES[day_index]
                busiest_hour = hour

    return CommitRhythm(
        matrix=tuple(tuple(row) for row in grid),
        total_commits=len(commits),
        max_count=max_count,
        busiest_day=busiest_day,
        busiest_hour=busiest_hour,
        busiest_count=max_count,
    )


def analyze_weekly_activity(
    commits: Sequence[CommitRecord],
    max_weeks: int = 16,
) -> tuple[WeeklyActivity, ...]:
    if not commits:
        return ()

    commits_by_week: dict[str, int] = defaultdict(int)
    lines_by_week: dict[str, int] = defaultdict(int)

    for commit in commits:
        local_date = commit.authored_at.date()
        week_monday = local_date - timedelta(days=local_date.weekday())
        week_key = week_monday.isoformat()
        commits_by_week[week_key] += 1
        lines_by_week[week_key] += commit.lines_changed

    ordered_weeks = sorted(commits_by_week)[-max_weeks:]
    return tuple(
        WeeklyActivity(
            week_start=week_key,
            commits=commits_by_week[week_key],
            lines_changed=lines_by_week[week_key],
        )
        for week_key in ordered_weeks
    )
