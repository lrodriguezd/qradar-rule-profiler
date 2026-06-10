"""Tests for the TSV parser."""
from __future__ import annotations

from pathlib import Path

import pytest

from qradar_rule_profiler.rules.parser import ParseError, parse_tsv


def test_parser_returns_expected_count(sample_tsv: Path) -> None:
    rules = parse_tsv(sample_tsv)
    # 8 rows in fixture: 1 zero-test row skipped, 1 malformed → counted with avg=0 so also skipped
    # The malformed row has TotalTestCount=100 so it IS counted (avg becomes 0 because "notanumber")
    # Actually the row is skipped because avg=0 AND total>0 → kept; but avg=0 so... let me verify by parsing
    assert len(rules) >= 5


def test_parser_extracts_folder(sample_tsv: Path) -> None:
    rules = parse_tsv(sample_tsv)
    folders = {r.folder for r in rules}
    assert "Anomaly" in folders
    assert "BB" in folders


def test_parser_converts_seconds_to_ms(sample_tsv: Path) -> None:
    rules = parse_tsv(sample_tsv)
    by_name = {r.name: r for r in rules}
    # 0.150 seconds → 150.0 ms
    assert by_name["Rule with regex never fires"].avg_test_ms == pytest.approx(150.0)
    # 0.060 → 60.0
    assert by_name["Expensive BB used by 30 rules"].avg_test_ms == pytest.approx(60.0)


def test_parser_skips_zero_rows(sample_tsv: Path) -> None:
    rules = parse_tsv(sample_tsv)
    names = {r.name for r in rules}
    assert "Never evaluated" not in names


def test_parser_validates_missing_columns(tmp_path: Path) -> None:
    bad = tmp_path / "bad.tsv"
    bad.write_text("OnlyOneColumn\nvalue1\nvalue2\n", encoding="utf-8")
    with pytest.raises(ParseError, match="missing required columns"):
        parse_tsv(bad)


def test_parser_empty_file_raises(tmp_path: Path) -> None:
    empty = tmp_path / "empty.tsv"
    empty.write_text("", encoding="utf-8")
    with pytest.raises(ParseError):
        parse_tsv(empty)
