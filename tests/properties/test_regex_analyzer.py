"""Tests for the regex anti-pattern analyzer."""
from __future__ import annotations

from qradar_rule_profiler.models import Severity
from qradar_rule_profiler.properties.regex_analyzer import analyze_regex


def _categories(issues):
    return [i.category for i in issues]


def test_empty_pattern_returns_no_issues() -> None:
    assert analyze_regex("") == []


def test_detects_catastrophic_backtracking() -> None:
    issues = analyze_regex("(.+)+(.+)+")
    cats = _categories(issues)
    assert "backtracking" in cats
    crit = [i for i in issues if i.severity == Severity.CRITICAL]
    assert len(crit) >= 1


def test_detects_single_lazy_quantifier() -> None:
    issues = analyze_regex(".*?suffix")
    cats = _categories(issues)
    assert "lazy" in cats
    lazy = [i for i in issues if i.category == "lazy"]
    assert lazy[0].severity == Severity.MEDIUM


def test_detects_multiple_lazy_quantifiers() -> None:
    issues = analyze_regex(".*?key=.*?val=.*?")
    lazy = [i for i in issues if i.category == "lazy"]
    assert lazy and lazy[0].severity == Severity.HIGH


def test_detects_heavy_alternation() -> None:
    issues = analyze_regex("(a|b|c|d|e|f)")
    alt = [i for i in issues if i.category == "alternation"]
    assert alt and alt[0].severity == Severity.HIGH


def test_detects_lookahead() -> None:
    issues = analyze_regex("user=(?=admin)([^\\s]+)")
    cats = _categories(issues)
    assert "lookaround" in cats


def test_detects_long_regex() -> None:
    issues = analyze_regex("a" * 200)
    cats = _categories(issues)
    assert "length" in cats


def test_detects_missing_anchors() -> None:
    issues = analyze_regex("[a-z]+")
    cats = _categories(issues)
    assert "anchor" in cats


def test_anchored_pattern_not_flagged_for_anchor() -> None:
    issues = analyze_regex("^foo$")
    cats = _categories(issues)
    assert "anchor" not in cats
