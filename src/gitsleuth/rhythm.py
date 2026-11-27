from collections.abc import Sequence

from gitsleuth.models import CommitRecord, CommitRhythm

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
