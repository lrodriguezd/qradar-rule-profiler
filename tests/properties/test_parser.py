"""Tests for the .tabular parser."""
from __future__ import annotations

from pathlib import Path

import pytest

from qradar_rule_profiler.properties.parser import ParseError, parse_tabular


def test_parser_returns_records(sample_tabular: Path) -> None:
    props = parse_tabular(sample_tabular)
    assert len(props) >= 7  # the malformed row is skipped or returns 0 avg


def test_parser_extracts_name_from_mbean(sample_tabular: Path) -> None:
    props = parse_tabular(sample_tabular)
    names = {p.name for p in props}
    assert "user-extractor" in names
    assert "catastrophic-regex" in names


def test_parser_skips_never_called_rows(sample_tabular: Path) -> None:
    props = parse_tabular(sample_tabular)
    names = {p.name for p in props}
    assert "never-called" not in names


def test_parser_validates_columns(tmp_path: Path) -> None:
    bad = tmp_path / "bad.tabular"
    bad.write_text("OnlyOneColumn\nvalue1\n", encoding="utf-8")
    with pytest.raises(ParseError, match="missing required columns"):
        parse_tabular(bad)


def test_parser_empty_raises(tmp_path: Path) -> None:
    empty = tmp_path / "empty.tabular"
    empty.write_text("", encoding="utf-8")
    with pytest.raises(ParseError):
        parse_tabular(empty)


def test_parser_preserves_cancellations(sample_tabular: Path) -> None:
    props = parse_tabular(sample_tabular)
    by_name = {p.name: p for p in props}
    assert by_name["catastrophic-regex"].times_cancelled == 150
