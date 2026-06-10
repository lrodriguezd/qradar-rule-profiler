"""Tests for the properties severity classification + recommendations."""
from __future__ import annotations

from qradar_rule_profiler.models import Action, Severity
from qradar_rule_profiler.properties.analyzer import (
    analyze,
    classify_severity,
    recommend,
    summarize,
)
from qradar_rule_profiler.properties.models import Property
from qradar_rule_profiler.properties.thresholds import PropertyThresholds

T = PropertyThresholds()


def _p(**overrides) -> Property:
    defaults = dict(
        name="x", pattern="user=([^\\s]+)", mbean="", times_called=100,
        times_cancelled=0, avg_ns=10_000, max_ns=20_000, min_ns=5_000,
        source_file="t.tabular",
    )
    defaults.update(overrides)
    return Property(**defaults)


def test_classify_severity_buckets() -> None:
    assert classify_severity(600_000, T) == Severity.CRITICAL
    assert classify_severity(500_000, T) == Severity.CRITICAL
    assert classify_severity(200_000, T) == Severity.HIGH
    assert classify_severity(50_000, T) == Severity.MEDIUM
    assert classify_severity(5_000, T) == Severity.LOW


def test_cancellations_force_disable() -> None:
    p = _p(times_cancelled=100, avg_ns=50_000)
    rec = recommend(p, T)
    assert rec.action == Action.DISABLE
    assert any("cancellation" in d.lower() for d in rec.details)


def test_rewrite_on_critical_high_volume() -> None:
    p = _p(avg_ns=600_000, times_called=5000)
    rec = recommend(p, T)
    assert rec.action == Action.REWRITE


def test_review_on_critical_low_volume() -> None:
    p = _p(avg_ns=600_000, times_called=10)
    rec = recommend(p, T)
    assert rec.action == Action.REVIEW


def test_optimize_on_high_band() -> None:
    p = _p(avg_ns=300_000, times_called=500)
    rec = recommend(p, T)
    assert rec.action == Action.OPTIMIZE


def test_review_escalation_for_medium() -> None:
    p = _p(avg_ns=60_000, times_called=500)
    rec = recommend(p, T)
    assert rec.action == Action.REVIEW


def test_monitor_when_healthy() -> None:
    p = _p(avg_ns=5_000, times_called=100, pattern="^foo$")
    rec = recommend(p, T)
    assert rec.action == Action.MONITOR


def test_spike_warning_appears() -> None:
    p = _p(avg_ns=10_000, max_ns=500_000)
    rec = recommend(p, T)
    assert any("peak" in d.lower() or "ratio" in d.lower() for d in rec.details)


def test_analyze_sorts_cancellations_first() -> None:
    p1 = _p(name="fast", avg_ns=5_000)
    p2 = _p(name="cancelled-but-cheap", avg_ns=1_000, times_cancelled=10)
    p3 = _p(name="slow", avg_ns=900_000)
    out = analyze([p1, p2, p3], T)
    # Cancelled first (regardless of avg), then by avg desc
    assert out[0].property.name == "cancelled-but-cheap"
    assert out[1].property.name == "slow"
    assert out[2].property.name == "fast"


def test_summarize_counts() -> None:
    props = [
        _p(name="c1", avg_ns=600_000),
        _p(name="h1", avg_ns=250_000),
        _p(name="m1", avg_ns=60_000),
        _p(name="l1", avg_ns=5_000),
        _p(name="cancel", avg_ns=10_000, times_cancelled=5),
    ]
    analyzed = analyze(props, T)
    s = summarize(analyzed, "test", T)
    assert s.critical_count == 1
    assert s.high_count == 1
    assert s.medium_count == 1
    assert s.cancelled_count == 1
    assert s.total_properties == 5


def test_regex_issues_propagated() -> None:
    p = _p(pattern="(.+)+(.+)+", avg_ns=10_000)
    rec = recommend(p, T)
    assert any(i.category == "backtracking" for i in rec.regex_issues)
