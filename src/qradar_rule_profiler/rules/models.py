"""Dataclasses for the Rules domain."""
from __future__ import annotations

from dataclasses import dataclass, field

from ..models import Action, Severity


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
    def avg_test_ms(self) -> float:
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
