from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True, slots=True)
class AnalysisConfig:
    since: str | None = None
    top_limit: int = 15
    half_life_days: float = 90.0
    ownership_risk_threshold: float = 0.80
    max_files_per_commit: int = 50
    min_shared_commits: int = 2
    follow_renames: bool = True
    exclude_patterns: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class FileChange:
    path: str
    insertions: int
    deletions: int
    is_binary: bool = False
    previous_path: str | None = None

    @property
    def lines_changed(self) -> int:
        return self.insertions + self.deletions


@dataclass(frozen=True, slots=True)
class CommitRecord:
    sha: str
    author_name: str
    author_email: str
    authored_at: datetime
    subject: str
    files: tuple[FileChange, ...]

    @property
    def file_count(self) -> int:
        return len({file_change.path for file_change in self.files})

    @property
    def lines_changed(self) -> int:
        return sum(file_change.lines_changed for file_change in self.files)


@dataclass(frozen=True, slots=True)
class HotspotEntry:
    path: str
    score: float
    normalized_score: float
    commits: int
    weighted_commits: float
    lines_changed: int
    insertions: int
    deletions: int
    refactor_ratio: float
    last_changed: datetime


@dataclass(frozen=True, slots=True)
class AuthorShare:
    author: str
    changes: int
    share: float


@dataclass(frozen=True, slots=True)
class BusFactorEntry:
    path: str
    top_author: str
    top_author_share: float
    top_author_changes: int
    total_changes: int
    author_count: int
    effective_authors: float
    is_at_risk: bool
    author_shares: tuple[AuthorShare, ...]


@dataclass(frozen=True, slots=True)
class CouplingPair:
    file_a: str
    file_b: str
    shared_commits: int
    file_a_commits: int
    file_b_commits: int
    support: float
    confidence: float
    confidence_a_to_b: float
    confidence_b_to_a: float
    jaccard: float
    lift: float


@dataclass(frozen=True, slots=True)
class CommitRhythm:
    matrix: tuple[tuple[int, ...], ...]
    total_commits: int
    max_count: int
    busiest_day: str
    busiest_hour: int
    busiest_count: int


@dataclass(frozen=True, slots=True)
class AuthorSummary:
    author: str
    commits: int
    files_touched: int
    insertions: int
    deletions: int
    sole_risk_files: int


@dataclass(frozen=True, slots=True)
class WeeklyActivity:
    week_start: str
    commits: int
    lines_changed: int


@dataclass(frozen=True, slots=True)
class CriticalRiskEntry:
    path: str
    hotspot_score: float
    normalized_hotspot: float
    top_author: str
    top_author_share: float
    commits: int
    lines_changed: int
    risk_index: float


@dataclass(frozen=True, slots=True)
class RepositoryAnalysis:
    repo_name: str
    repo_path: Path
    config: AnalysisConfig
    since: str | None
    top_limit: int
    analyzed_at: datetime
    total_commits: int
    total_authors: int
    total_files: int
    total_insertions: int
    total_deletions: int
    first_commit_at: datetime | None
    last_commit_at: datetime | None
    median_commit_files: float
    median_commit_lines: float
    hotspots: tuple[HotspotEntry, ...]
    bus_factor: tuple[BusFactorEntry, ...]
    bus_factor_risk_count: int
    couplings: tuple[CouplingPair, ...]
    rhythm: CommitRhythm
    contributors: tuple[AuthorSummary, ...]
    weekly_activity: tuple[WeeklyActivity, ...]
    critical_risks: tuple[CriticalRiskEntry, ...]
