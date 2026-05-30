"""Dataclasses representing parsed rules and analyzer output."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Severity(str, Enum):
    """Severity buckets based on average test time."""

    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

    @property
    def color(self) -> str:
        return {
            Severity.CRITICAL: "#dc2626",
            Severity.HIGH: "#ea580c",
            Severity.MEDIUM: "#ca8a04",
            Severity.LOW: "#16a34a",
        }[self]

    @property
    def icon(self) -> str:
        return {
            Severity.CRITICAL: "🔴",
            Severity.HIGH: "🟠",
            Severity.MEDIUM: "🟡",
            Severity.LOW: "🟢",
        }[self]


class Action(str, Enum):
    """Recommended action for a rule."""

    DISABLE = "DISABLE"
    REWRITE = "REWRITE"
    OPTIMIZE_BB = "OPTIMIZE_BB"
    OPTIMIZE = "OPTIMIZE"
    REVIEW = "REVIEW"
    MONITOR = "MONITOR"

    @property
    def priority(self) -> int:
        """Lower is more urgent."""
        return {
            Action.DISABLE: 1,
            Action.REWRITE: 1,
            Action.OPTIMIZE_BB: 2,
            Action.OPTIMIZE: 2,
            Action.REVIEW: 3,
            Action.MONITOR: 4,
        }[self]

    @property
    def color(self) -> str:
        return {
            Action.DISABLE: "#dc2626",
            Action.REWRITE: "#9333ea",
            Action.OPTIMIZE_BB: "#ea580c",
            Action.OPTIMIZE: "#d97706",
            Action.REVIEW: "#2563eb",
            Action.MONITOR: "#16a34a",
        }[self]


@dataclass(frozen=True)
class Rule:
    """A single QRadar custom rule with its performance metrics."""

    name: str
    folder: str
    rule_id: str
    avg_test_ms: float
    max_test_ms: float
    alltime_max_ms: float
    fired_count: int
    total_test_count: int
    total_test_time_s: float
    capacity_eps: float
    alltime_capacity_eps: float
    response_count: int
    max_test_timestamp: str = ""
    mbean: str = ""

    @property
    def is_building_block(self) -> bool:
        """Heuristic: rule is a Building Block (referenced by other rules)."""
        return "BB" in self.name or "BB" in self.folder

    @property
    def cumulative_cpu_s(self) -> float:
        """Cumulative CPU consumed across all evaluations of this rule."""
        return self.avg_test_ms * self.total_test_count / 1000.0


@dataclass(frozen=True)
class Recommendation:
    """Recommendation produced by the analyzer for a single rule."""

    action: Action
    severity: Severity
    details: list[str] = field(default_factory=list)
    qradar_edit_url: str | None = None


@dataclass(frozen=True)
class AnalyzedRule:
    """A rule paired with its recommendation."""

    rule: Rule
    recommendation: Recommendation

    @property
    def avg_test_ms(self) -> float:  # convenience for sorting/templates
        return self.rule.avg_test_ms


@dataclass(frozen=True)
class ReportSummary:
    """Aggregate metrics for the full set of analyzed rules."""

    total_rules: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    cumulative_cpu_s: float
    source_label: str
