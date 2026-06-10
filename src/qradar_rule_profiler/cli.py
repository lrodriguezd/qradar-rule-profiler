"""Command-line interface.

Layout::

    qradar-rule-profiler rules <report|check|compare> ...
    qradar-rule-profiler properties <report|check|compare> ...

    # Backward-compatible aliases for v0.1.x users (operate on rules):
    qradar-rule-profiler report ...
    qradar-rule-profiler check ...
    qradar-rule-profiler compare ...
"""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from . import __version__
from .models import Severity

# Rules domain
from .properties import analyzer as p_analyzer
from .properties import parser as p_parser
from .properties.anonymizer import anonymize_analyzed as p_anonymize
from .properties.anonymizer import derive_secret as p_derive_secret
from .properties.thresholds import DEFAULT as P_DEFAULT
from .properties.thresholds import PropertyThresholds
from .renderers.properties import csv_renderer as p_csv
from .renderers.properties import html as p_html
from .renderers.properties import json_renderer as p_json
from .renderers.properties import markdown as p_md
from .renderers.rules import csv_renderer as r_csv
from .renderers.rules import html as r_html
from .renderers.rules import json_renderer as r_json
from .renderers.rules import markdown as r_md
from .rules import analyzer as r_analyzer
from .rules import parser as r_parser
from .rules.anonymizer import anonymize_analyzed as r_anonymize
from .rules.anonymizer import derive_secret as r_derive_secret
from .rules.thresholds import DEFAULT as R_DEFAULT
from .rules.thresholds import Thresholds as RThresholds

logger = logging.getLogger("qradar_rule_profiler")

EXIT_OK = 0
EXIT_USER_ERROR = 1
EXIT_PARSE_ERROR = 2
EXIT_THRESHOLD_HIT = 10
EXIT_CANCELLATIONS = 11   # properties check: cancellations detected


def _setup_logging(verbosity: int) -> None:
    level = logging.WARNING - (verbosity * 10)
    logging.basicConfig(level=max(level, logging.DEBUG), format="[%(levelname)s] %(message)s")


def _add_common_io(p: argparse.ArgumentParser) -> None:
    p.add_argument("input_files", nargs="+", help="Input file(s)")
    p.add_argument("--config", type=Path, default=None,
                   help="TOML file with custom thresholds")
    p.add_argument("--anonymize", action="store_true",
                   help="Hash sensitive fields in output")
    p.add_argument("--anonymize-seed", type=str, default=None,
                   help="Seed for stable anonymization across runs")
    p.add_argument("-v", "--verbose", action="count", default=0,
                   help="-v INFO, -vv DEBUG")


def _resolve_output(args: argparse.Namespace, *, prefix: str) -> Path:
    if args.output:
        return Path(args.output)
    ext = {"html": "html", "json": "json", "csv": "csv", "md": "md"}[args.format]
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    return Path(f"qradar_{prefix}_{ts}.{ext}")


# ─────────────────────────────────────────────────────────────────────────────
# Rules domain command handlers
# ─────────────────────────────────────────────────────────────────────────────
def _rules_load_thresholds(path: Path | None) -> RThresholds:
    if path is None:
        return R_DEFAULT
    if not path.exists():
        print(f"[ERROR] config file not found: {path}", file=sys.stderr)
        sys.exit(EXIT_USER_ERROR)
    return RThresholds.from_toml(path)


def _rules_parse(paths: list[str]) -> list[Any]:
    missing = [p for p in paths if not Path(p).exists()]
    if missing:
        print(f"[ERROR] file(s) not found: {missing}", file=sys.stderr)
        sys.exit(EXIT_USER_ERROR)
    try:
        return r_parser.parse_many(paths)
    except r_parser.ParseError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(EXIT_PARSE_ERROR)


def cmd_rules_report(args: argparse.Namespace) -> int:
    _setup_logging(args.verbose)
    t = _rules_load_thresholds(args.config)
    rules = _rules_parse(args.input_files)
    filtered = [r for r in rules if r.avg_test_ms >= args.threshold_ms]
    logger.info("Rules above %s ms: %d / %d total", args.threshold_ms, len(filtered), len(rules))

    analyzed = r_analyzer.analyze(filtered, t)
    anonymized = False
    if args.anonymize:
        analyzed = r_anonymize(analyzed, r_derive_secret(args.anonymize_seed))
        anonymized = True

    source_label = ", ".join(Path(p).name for p in args.input_files)
    summary = r_analyzer.summarize(analyzed, source_label, t)

    if args.format == "html":
        out = r_html.render(analyzed, summary, source_label=source_label, top_n=args.top,
                            threshold_ms=args.threshold_ms, anonymized=anonymized, thresholds=t)
    elif args.format == "json":
        out = r_json.render(analyzed[: args.top], summary, source_label=source_label)
    elif args.format == "csv":
        out = r_csv.render(analyzed[: args.top])
    else:  # md
        out = r_md.render(analyzed, summary, source_label=source_label, top_n=args.top)

    out_path = _resolve_output(args, prefix="rules_report")
    out_path.write_text(out, encoding="utf-8")
    print(f"[OK] Rules report written to: {out_path}")
    print(f"     Critical : {summary.critical_count}")
    print(f"     High     : {summary.high_count}")
    print(f"     Medium   : {summary.medium_count}")
    return EXIT_OK


def cmd_rules_check(args: argparse.Namespace) -> int:
    _setup_logging(args.verbose)
    t = _rules_load_thresholds(args.config)
    rules = _rules_parse(args.input_files)
    filtered = [r for r in rules if r.avg_test_ms >= args.threshold_ms]
    analyzed = r_analyzer.analyze(filtered, t)

    severity_order = {
        Severity.CRITICAL: 4, Severity.HIGH: 3, Severity.MEDIUM: 2, Severity.LOW: 1,
    }
    fail_at = Severity[args.fail_at.upper()]
    fail_score = severity_order[fail_at]

    hits = [a for a in analyzed if severity_order[a.recommendation.severity] >= fail_score]
    if hits:
        print(f"[FAIL] {len(hits)} rule(s) at severity >= {fail_at.value}")
        for a in hits[:10]:
            print(f"  - {a.recommendation.severity.value:8s} {a.rule.avg_test_ms:6.1f}ms  {a.rule.name}")
        if len(hits) > 10:
            print(f"  ... and {len(hits) - 10} more")
        return EXIT_THRESHOLD_HIT
    print(f"[OK] No rules at severity >= {fail_at.value}")
    return EXIT_OK


def cmd_rules_compare(args: argparse.Namespace) -> int:
    _setup_logging(args.verbose)
    t = _rules_load_thresholds(args.config)
    if len(args.input_files) < 2:
        print("[ERROR] compare requires at least 2 input files", file=sys.stderr)
        return EXIT_USER_ERROR

    rows: list[tuple[str, int, int, int]] = []
    for path in args.input_files:
        rules = _rules_parse([path])
        filtered = [r for r in rules if r.avg_test_ms >= args.threshold_ms]
        analyzed = r_analyzer.analyze(filtered, t)
        summary = r_analyzer.summarize(analyzed, path, t)
        rows.append((Path(path).name, summary.critical_count, summary.high_count, summary.medium_count))

    name_w = max(len(r[0]) for r in rows)
    print(f"\n{'Source':<{name_w}}  Critical   High   Medium")
    print("-" * (name_w + 27))
    for name, c, h, m in rows:
        print(f"{name:<{name_w}}  {c:>8}  {h:>5}  {m:>7}")
    return EXIT_OK


# ─────────────────────────────────────────────────────────────────────────────
# Properties domain command handlers
# ─────────────────────────────────────────────────────────────────────────────
def _props_load_thresholds(path: Path | None) -> PropertyThresholds:
    if path is None:
        return P_DEFAULT
    if not path.exists():
        print(f"[ERROR] config file not found: {path}", file=sys.stderr)
        sys.exit(EXIT_USER_ERROR)
    return PropertyThresholds.from_toml(path)


def _props_parse(paths: list[str]) -> list[Any]:
    missing = [p for p in paths if not Path(p).exists()]
    if missing:
        print(f"[ERROR] file(s) not found: {missing}", file=sys.stderr)
        sys.exit(EXIT_USER_ERROR)
    try:
        return p_parser.parse_many(paths)
    except p_parser.ParseError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(EXIT_PARSE_ERROR)


def cmd_props_report(args: argparse.Namespace) -> int:
    _setup_logging(args.verbose)
    t = _props_load_thresholds(args.config)
    props = _props_parse(args.input_files)
    threshold_ns = args.threshold_ms * 1_000_000
    filtered = [p for p in props if p.avg_ns >= threshold_ns or p.has_cancellations]
    logger.info("Properties shown: %d / %d total (above %s ms or with cancellations)",
                len(filtered), len(props), args.threshold_ms)

    analyzed = p_analyzer.analyze(filtered, t)
    anonymized = False
    if args.anonymize:
        analyzed = p_anonymize(analyzed, p_derive_secret(args.anonymize_seed))
        anonymized = True

    source_label = ", ".join(Path(p).name for p in args.input_files)
    summary = p_analyzer.summarize(analyzed, source_label, t)

    if args.format == "html":
        out = p_html.render(analyzed, summary, source_label=source_label, top_n=args.top,
                            threshold_ms=args.threshold_ms, anonymized=anonymized, thresholds=t)
    elif args.format == "json":
        out = p_json.render(analyzed[: args.top], summary, source_label=source_label)
    elif args.format == "csv":
        out = p_csv.render(analyzed[: args.top])
    else:  # md
        out = p_md.render(analyzed, summary, source_label=source_label, top_n=args.top)

    out_path = _resolve_output(args, prefix="properties_report")
    out_path.write_text(out, encoding="utf-8")
    print(f"[OK] Properties report written to: {out_path}")
    print(f"     Cancelled (CRE bypass) : {summary.cancelled_count}")
    print(f"     Critical               : {summary.critical_count}")
    print(f"     High                   : {summary.high_count}")
    print(f"     Medium                 : {summary.medium_count}")
    return EXIT_OK


def cmd_props_check(args: argparse.Namespace) -> int:
    _setup_logging(args.verbose)
    t = _props_load_thresholds(args.config)
    props = _props_parse(args.input_files)
    analyzed = p_analyzer.analyze(props, t)

    cancelled = [a for a in analyzed if a.property.has_cancellations]
    if cancelled and args.fail_on_cancelled:
        print(f"[FAIL] {len(cancelled)} property/properties with cancellations (CRE bypass)")
        for a in cancelled[:10]:
            print(f"  - {a.property.times_cancelled:>6} cancelled "
                  f"({a.property.cancel_pct:5.1f}%)  {a.property.name}")
        if len(cancelled) > 10:
            print(f"  ... and {len(cancelled) - 10} more")
        return EXIT_CANCELLATIONS

    severity_order = {
        Severity.CRITICAL: 4, Severity.HIGH: 3, Severity.MEDIUM: 2, Severity.LOW: 1,
    }
    fail_at = Severity[args.fail_at.upper()]
    fail_score = severity_order[fail_at]
    hits = [a for a in analyzed if severity_order[a.recommendation.severity] >= fail_score]
    if hits:
        print(f"[FAIL] {len(hits)} property/properties at severity >= {fail_at.value}")
        for a in hits[:10]:
            print(f"  - {a.recommendation.severity.value:8s} {a.property.avg_ms:7.3f}ms  {a.property.name}")
        if len(hits) > 10:
            print(f"  ... and {len(hits) - 10} more")
        return EXIT_THRESHOLD_HIT
    print(f"[OK] No properties at severity >= {fail_at.value} (cancellations: {len(cancelled)})")
    return EXIT_OK


def cmd_props_compare(args: argparse.Namespace) -> int:
    _setup_logging(args.verbose)
    t = _props_load_thresholds(args.config)
    if len(args.input_files) < 2:
        print("[ERROR] compare requires at least 2 input files", file=sys.stderr)
        return EXIT_USER_ERROR

    rows: list[tuple[str, int, int, int, int]] = []
    for path in args.input_files:
        props = _props_parse([path])
        analyzed = p_analyzer.analyze(props, t)
        summary = p_analyzer.summarize(analyzed, path, t)
        rows.append((Path(path).name, summary.cancelled_count, summary.critical_count,
                     summary.high_count, summary.medium_count))

    name_w = max(len(r[0]) for r in rows)
    print(f"\n{'Source':<{name_w}}  Cancelled  Critical   High   Medium")
    print("-" * (name_w + 37))
    for name, can, c, h, m in rows:
        print(f"{name:<{name_w}}  {can:>9}  {c:>8}  {h:>5}  {m:>7}")
    return EXIT_OK


# ─────────────────────────────────────────────────────────────────────────────
# Parser builder
# ─────────────────────────────────────────────────────────────────────────────
def _attach_rules_report(p: argparse.ArgumentParser) -> None:
    _add_common_io(p)
    p.add_argument("--threshold-ms", type=float, default=10.0,
                   help="Only analyze rules with avg test time >= N ms (default: 10)")
    p.add_argument("--format", choices=["html", "json", "csv", "md"], default="html")
    p.add_argument("--top", type=int, default=100)
    p.add_argument("--output", "-o", type=str, default=None)
    p.set_defaults(func=cmd_rules_report)


def _attach_rules_check(p: argparse.ArgumentParser) -> None:
    _add_common_io(p)
    p.add_argument("--threshold-ms", type=float, default=10.0)
    p.add_argument("--fail-at", choices=["critical", "high", "medium", "low"], default="critical")
    p.set_defaults(func=cmd_rules_check)


def _attach_rules_compare(p: argparse.ArgumentParser) -> None:
    _add_common_io(p)
    p.add_argument("--threshold-ms", type=float, default=10.0)
    p.set_defaults(func=cmd_rules_compare)


def _attach_props_report(p: argparse.ArgumentParser) -> None:
    _add_common_io(p)
    p.add_argument("--threshold-ms", type=float, default=0.02)
    p.add_argument("--format", choices=["html", "json", "csv", "md"], default="html")
    p.add_argument("--top", type=int, default=100)
    p.add_argument("--output", "-o", type=str, default=None)
    p.set_defaults(func=cmd_props_report)


def _attach_props_check(p: argparse.ArgumentParser) -> None:
    _add_common_io(p)
    p.add_argument("--fail-at", choices=["critical", "high", "medium", "low"], default="critical")
    p.add_argument("--fail-on-cancelled", action="store_true", default=True,
                   help="Exit non-zero if any property has cancellations (default: True)")
    p.add_argument("--no-fail-on-cancelled", dest="fail_on_cancelled", action="store_false",
                   help="Do not fail on cancellations (only on severity)")
    p.set_defaults(func=cmd_props_check)


def _attach_props_compare(p: argparse.ArgumentParser) -> None:
    _add_common_io(p)
    p.set_defaults(func=cmd_props_compare)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qradar-rule-profiler",
        description="Analyze IBM QRadar CRE performance (rules + properties) from JMX exports.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # Legacy top-level (backward compat with v0.1.x - operate on rules)
    _attach_rules_report(sub.add_parser("report", help="(alias for 'rules report')"))
    _attach_rules_check(sub.add_parser("check", help="(alias for 'rules check')"))
    _attach_rules_compare(sub.add_parser("compare", help="(alias for 'rules compare')"))

    # Nested: rules
    p_rules = sub.add_parser("rules", help="QRadar Custom Rules analyzer")
    rsub = p_rules.add_subparsers(dest="rules_command", required=True)
    _attach_rules_report(rsub.add_parser("report"))
    _attach_rules_check(rsub.add_parser("check"))
    _attach_rules_compare(rsub.add_parser("compare"))

    # Nested: properties
    p_props = sub.add_parser("properties", help="QRadar Custom Properties analyzer")
    psub = p_props.add_subparsers(dest="props_command", required=True)
    _attach_props_report(psub.add_parser("report"))
    _attach_props_check(psub.add_parser("check"))
    _attach_props_compare(psub.add_parser("compare"))

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
