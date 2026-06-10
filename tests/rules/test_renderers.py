"""Tests for the four output renderers."""
from __future__ import annotations

import json
from pathlib import Path

from qradar_rule_profiler.renderers.rules import csv_renderer, html, json_renderer, markdown
from qradar_rule_profiler.rules.analyzer import analyze, summarize
from qradar_rule_profiler.rules.parser import parse_tsv


def _setup(sample_tsv: Path):
    rules = parse_tsv(sample_tsv)
    analyzed = analyze(rules)
    summary = summarize(analyzed, "sample.tsv")
    return analyzed, summary


def test_html_renderer_escapes_special_chars(sample_tsv: Path, tmp_path: Path) -> None:
    """A rule name containing < and > must NOT break the HTML structure."""
    from qradar_rule_profiler.rules.analyzer import recommend
    from qradar_rule_profiler.rules.models import AnalyzedRule, Rule
    rule = Rule(
        name="<script>alert(1)</script>",
        folder="</td><td>injection",
        rule_id="1", avg_test_ms=100, max_test_ms=100, alltime_max_ms=100,
        fired_count=0, total_test_count=1000, total_test_time_s=100,
        capacity_eps=0, alltime_capacity_eps=0, response_count=0,
    )
    a = AnalyzedRule(rule=rule, recommendation=recommend(rule))
    summary = summarize([a], "test")
    out = html.render([a], summary, source_label="test", top_n=10, threshold_ms=10)
    # raw < and > from the malicious name must be escaped, not present as tags
    assert "<script>alert(1)</script>" not in out
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in out


def test_html_renderer_runs_on_real_data(sample_tsv: Path) -> None:
    analyzed, summary = _setup(sample_tsv)
    out = html.render(analyzed, summary, source_label="sample.tsv", top_n=20, threshold_ms=10)
    assert "<html" in out
    assert "QRadar" in out


def test_json_renderer_is_valid_json(sample_tsv: Path) -> None:
    analyzed, summary = _setup(sample_tsv)
    raw = json_renderer.render(analyzed, summary, source_label="sample.tsv")
    parsed = json.loads(raw)
    assert "rules" in parsed
    assert "summary" in parsed
    assert parsed["schema_version"] == "1"


def test_csv_renderer_has_header_and_rows(sample_tsv: Path) -> None:
    analyzed, _ = _setup(sample_tsv)
    out = csv_renderer.render(analyzed)
    lines = out.strip().split("\n")
    assert lines[0].startswith("rank,name,folder")
    assert len(lines) >= 2  # header + at least 1 row


def test_markdown_renderer_has_table(sample_tsv: Path) -> None:
    analyzed, summary = _setup(sample_tsv)
    out = markdown.render(analyzed, summary, source_label="sample.tsv", top_n=10)
    assert "| # | Rule" in out
    assert "## Summary" in out
