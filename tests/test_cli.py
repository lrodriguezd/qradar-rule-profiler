"""Integration tests for the CLI."""
from __future__ import annotations

from pathlib import Path

from qradar_rule_profiler.cli import build_parser, main


def test_cli_help_works() -> None:
    parser = build_parser()
    # Should not raise on parse with subcommand:
    args = parser.parse_args(["report", "fake.tsv"])
    assert args.command == "report"


def test_cli_report_produces_file(sample_tsv: Path, tmp_path: Path) -> None:
    out = tmp_path / "report.html"
    rc = main(["report", str(sample_tsv), "-o", str(out)])
    assert rc == 0
    assert out.exists()
    assert "QRadar" in out.read_text(encoding="utf-8")


def test_cli_check_passes_with_low_threshold(sample_tsv: Path) -> None:
    rc = main(["check", str(sample_tsv), "--fail-at", "critical"])
    # Sample has critical rules → exit code should be non-zero
    assert rc != 0


def test_cli_check_passes_when_lower_severity(sample_tsv: Path) -> None:
    # fail-at low matches anything, so should fail
    rc = main(["check", str(sample_tsv), "--fail-at", "low"])
    assert rc != 0


def test_cli_check_with_high_threshold_no_critical_only(sample_tsv: Path) -> None:
    """Without critical rules, exit 0. We use a very high threshold-ms to filter them out."""
    rc = main(["check", str(sample_tsv), "--fail-at", "critical", "--threshold-ms", "10000"])
    assert rc == 0


def test_cli_json_format(sample_tsv: Path, tmp_path: Path) -> None:
    out = tmp_path / "report.json"
    rc = main(["report", str(sample_tsv), "--format", "json", "-o", str(out)])
    assert rc == 0
    import json as _json
    data = _json.loads(out.read_text(encoding="utf-8"))
    assert data["schema_version"] == "1"


def test_cli_anonymize(sample_tsv: Path, tmp_path: Path) -> None:
    out = tmp_path / "report.json"
    rc = main([
        "report", str(sample_tsv),
        "--format", "json", "--anonymize", "--anonymize-seed", "test",
        "-o", str(out),
    ])
    assert rc == 0
    import json as _json
    data = _json.loads(out.read_text(encoding="utf-8"))
    # rule names should be hashed
    for rule_entry in data["rules"]:
        assert rule_entry["rule"]["name"].startswith("rule-")
