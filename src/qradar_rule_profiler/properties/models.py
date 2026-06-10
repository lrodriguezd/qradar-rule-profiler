"""Dataclasses for the Properties domain."""
from __future__ import annotations

from dataclasses import dataclass, field

from ..models import Action, Severity


@dataclass(frozen=True)
class Property:
    """A QRadar custom property with its regex pattern and runtime metrics."""

    name: str
    pattern: str
    mbean: str
    times_called: int
    times_cancelled: int
    avg_ns: float
    max_ns: float
    min_ns: float
    source_file: str = ""

    @property
    def avg_ms(self) -> float:
        return self.avg_ns / 1_000_000.0

    @property
    def max_ms(self) -> float:
        return self.max_ns / 1_000_000.0

    @property
    def min_ms(self) -> float:
        return self.min_ns / 1_000_000.0

    @property
    def cancel_pct(self) -> float:
        """Percentage of cancellations over total calls."""
        if self.times_called == 0:
            return 0.0
        return (self.times_cancelled / self.times_called) * 100.0

    @property
    def has_cancellations(self) -> bool:
        """Cancellation > 0 means events bypass the CRE (silent data loss)."""
        return self.times_cancelled > 0

    @property
    def variance_ratio(self) -> float:
        """max_ns / avg_ns — spike detection."""
        if self.avg_ns <= 0:
            return 0.0
        return self.max_ns / self.avg_ns


@dataclass(frozen=True)
class RegexIssue:
    """An anti-performance pattern detected in a regex."""

    severity: Severity
    message: str
    category: str  # backtracking, lazy, greedy, alternation, lookaround, length, anchor


@dataclass(frozen=True)
class PropertyRecommendation:
    """Recommendation produced by the analyzer for a single property."""

    action: Action
    severity: Severity
    details: list[str] = field(default_factory=list)
    regex_issues: list[RegexIssue] = field(default_factory=list)


@dataclass(frozen=True)
class AnalyzedProperty:
    """A property paired with its recommendation."""

    property: Property
    recommendation: PropertyRecommendation

    @property
    def avg_ns(self) -> float:
        return self.property.avg_ns


@dataclass(frozen=True)
class PropertySummary:
    """Aggregate metrics for the full set of analyzed properties."""

    total_properties: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    cancelled_count: int  # ⚠️ The most important number — properties causing CRE bypass
    source_label: str
