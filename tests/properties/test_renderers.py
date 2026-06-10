"""Tests for the four properties renderers."""
from __future__ import annotations

import json
from pathlib import Path

from qradar_rule_profiler.properties.analyzer import analyze, recommend, summarize
from qradar_rule_profiler.properties.models import AnalyzedProperty, Property
from qradar_rule_profiler.properties.parser import parse_tabular
from qradar_rule_profiler.renderers.properties import csv_renderer, html, json_renderer, markdown


def _setup(sample_tabular: Path):
    props = parse_tabular(sample_tabular)
    analyzed = analyze(props)
    summary = summarize(analyzed, "sample.tabular")
    return analyzed, summary


def test_html_escapes_special_chars() -> None:
    p = Property(
        name="<script>alert(1)</script>",
        pattern="</td><td>injection",
        mbean="",
        times_called=1000, times_cancelled=0,
        avg_ns=600_000, max_ns=900_000, min_ns=100_000,
        source_file="x.tabular",
    )
    a = AnalyzedProperty(property=p, recommendation=recommend(p))
    s = summarize([a], "test")
    out = html.render([a], s, source_label="test", top_n=10, threshold_ms=0.01)
    # Raw < > from malicious input must NOT appear as tags
    assert "<script>alert(1)</script>" not in out
    assert "&lt;script&gt;" in out


def test_html_runs_on_real_fixture(sample_tabular: Path) -> None:
    analyzed, summary = _setup(sample_tabular)
    out = html.render(analyzed, summary, source_label="sample.tabular",
                      top_n=20, threshold_ms=0.01)
    assert "<html" in out
    assert "QRadar" in out


def test_json_is_valid_and_marks_kind(sample_tabular: Path) -> None:
    analyzed, summary = _setup(sample_tabular)
    raw = json_renderer.render(analyzed, summary, source_label="sample.tabular")
    parsed = json.loads(raw)
    assert parsed["kind"] == "properties"
    assert "properties" in parsed
    assert "summary" in parsed
    assert parsed["schema_version"] == "1"


def test_csv_has_header_rows(sample_tabular: Path) -> None:
    analyzed, _ = _setup(sample_tabular)
    out = csv_renderer.render(analyzed)
    lines = out.strip().split("\n")
    assert lines[0].startswith("rank,name,severity")
    assert len(lines) >= 2


def test_markdown_includes_cancellation_alert(sample_tabular: Path) -> None:
    analyzed, summary = _setup(sample_tabular)
    out = markdown.render(analyzed, summary, source_label="sample.tabular", top_n=10)
    if summary.cancelled_count > 0:
        assert "ALERT" in out or "38750138" in out
    assert "## Summary" in out
