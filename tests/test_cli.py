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


# ─────────────────────────────────────────────────────────────────────────────
# Nested 'rules' subcommand (explicit form)
# ─────────────────────────────────────────────────────────────────────────────
def test_cli_nested_rules_report(sample_tsv: Path, tmp_path: Path) -> None:
    out = tmp_path / "rules_explicit.html"
    rc = main(["rules", "report", str(sample_tsv), "-o", str(out)])
    assert rc == 0
    assert out.exists()


# ─────────────────────────────────────────────────────────────────────────────
# Properties subcommand
# ─────────────────────────────────────────────────────────────────────────────
def test_cli_props_report(sample_tabular: Path, tmp_path: Path) -> None:
    out = tmp_path / "props.html"
    rc = main(["properties", "report", str(sample_tabular), "-o", str(out)])
    assert rc == 0
    assert out.exists()
    assert "QRadar" in out.read_text(encoding="utf-8")


def test_cli_props_json(sample_tabular: Path, tmp_path: Path) -> None:
    out = tmp_path / "props.json"
    rc = main(["properties", "report", str(sample_tabular),
               "--format", "json", "-o", str(out)])
    assert rc == 0
    import json as _json
    data = _json.loads(out.read_text(encoding="utf-8"))
    assert data["kind"] == "properties"
    assert "properties" in data


def test_cli_props_check_fails_on_cancellations(sample_tabular: Path) -> None:
    """Sample has cancelled properties → check should fail."""
    rc = main(["properties", "check", str(sample_tabular)])
    assert rc != 0


def test_cli_props_check_ignore_cancellations(sample_tabular: Path) -> None:
    """With --no-fail-on-cancelled and high fail-at, may pass."""
    rc = main(["properties", "check", str(sample_tabular),
               "--no-fail-on-cancelled", "--fail-at", "critical"])
    # Sample has a critical-severity property → still fails
    assert rc != 0


def test_cli_props_anonymize(sample_tabular: Path, tmp_path: Path) -> None:
    out = tmp_path / "anon.json"
    rc = main(["properties", "report", str(sample_tabular),
               "--format", "json", "--anonymize", "--anonymize-seed", "k",
               "-o", str(out)])
    assert rc == 0
    import json as _json
    data = _json.loads(out.read_text(encoding="utf-8"))
    for entry in data["properties"]:
        assert entry["property"]["name"].startswith("prop-")
