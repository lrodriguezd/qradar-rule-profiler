"""Tests for severity classification and recommendation rules."""
from __future__ import annotations

from qradar_rule_profiler.models import Action, Severity
from qradar_rule_profiler.rules.analyzer import analyze, classify_severity, recommend, summarize
from qradar_rule_profiler.rules.models import Rule
from qradar_rule_profiler.rules.thresholds import Thresholds

T = Thresholds()


def _make_rule(**overrides) -> Rule:
    defaults = dict(
        name="x",
        folder="",
        rule_id="1",
        avg_test_ms=5.0,
        max_test_ms=10.0,
        alltime_max_ms=10.0,
        fired_count=0,
        total_test_count=0,
        total_test_time_s=0.0,
        capacity_eps=0.0,
        alltime_capacity_eps=0.0,
        response_count=0,
    )
    defaults.update(overrides)
    return Rule(**defaults)


def test_classify_severity_boundaries() -> None:
    assert classify_severity(150.0, T) == Severity.CRITICAL
    assert classify_severity(100.0, T) == Severity.CRITICAL
    assert classify_severity(50.0, T) == Severity.HIGH
    assert classify_severity(20.0, T) == Severity.MEDIUM
    assert classify_severity(5.0, T) == Severity.LOW


def test_recommend_disable_when_expensive_and_never_fired() -> None:
    r = _make_rule(avg_test_ms=150, fired_count=0, total_test_count=10000)
    rec = recommend(r, T)
    assert rec.action == Action.DISABLE


def test_recommend_rewrite_when_critical_high_volume() -> None:
    r = _make_rule(avg_test_ms=150, fired_count=5000, total_test_count=10000)
    rec = recommend(r, T)
    assert rec.action == Action.REWRITE


def test_recommend_optimize_bb_when_bb_and_costly() -> None:
    r = _make_rule(name="BB-OS-Detection", avg_test_ms=30, total_test_count=500)
    rec = recommend(r, T)
    assert rec.action == Action.OPTIMIZE_BB


def test_recommend_review_when_high_but_no_specific_trigger() -> None:
    r = _make_rule(avg_test_ms=60, total_test_count=100)
    rec = recommend(r, T)
    assert rec.action == Action.REVIEW


def test_recommend_optimize_when_high_volume_medium_time() -> None:
    r = _make_rule(avg_test_ms=30, total_test_count=5000)
    rec = recommend(r, T)
    assert rec.action == Action.OPTIMIZE


def test_recommend_monitor_when_healthy() -> None:
    r = _make_rule(avg_test_ms=5, total_test_count=100)
    rec = recommend(r, T)
    assert rec.action == Action.MONITOR


def test_recommend_includes_spike_warning() -> None:
    r = _make_rule(avg_test_ms=5, alltime_max_ms=200, max_test_ms=200, total_test_count=1000)
    rec = recommend(r, T)
    assert any("peak" in d.lower() or "ratio" in d.lower() for d in rec.details)


def test_analyze_sorts_by_avg_desc() -> None:
    rules = [_make_rule(name="a", avg_test_ms=10), _make_rule(name="b", avg_test_ms=100), _make_rule(name="c", avg_test_ms=50)]
    out = analyze(rules, T)
    assert [a.rule.name for a in out] == ["b", "c", "a"]


def test_summarize_counts_severities() -> None:
    rules = [
        _make_rule(name="crit", avg_test_ms=200, total_test_count=1, fired_count=0),
        _make_rule(name="high", avg_test_ms=80, total_test_count=1, fired_count=0),
        _make_rule(name="med", avg_test_ms=30, total_test_count=1, fired_count=0),
        _make_rule(name="low", avg_test_ms=5, total_test_count=1, fired_count=0),
    ]
    analyzed = analyze(rules, T)
    summary = summarize(analyzed, "test", T)
    assert summary.critical_count == 1
    assert summary.high_count == 1
    assert summary.medium_count == 1
    assert summary.low_count == 1
    assert summary.total_rules == 4
