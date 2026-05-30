"""Command-line interface for qradar-rule-profiler.

Subcommands:
    report   — generate a report (HTML / JSON / CSV / Markdown)
    compare  — diff two TSV exports (e.g., pre/post optimization)
    check    — exit non-zero if any rule exceeds a severity threshold (CI gating)
"""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

from . import __version__
from .analyzer import analyze, summarize
from .anonymizer import anonymize_analyzed, derive_secret
from .models import AnalyzedRule, Severity
from .parser import ParseError, parse_many
from .renderers import csv_renderer, html, json_renderer, markdown
from .thresholds import DEFAULT, Thresholds

logger = logging.getLogger("qradar_rule_profiler")

EXIT_OK = 0
EXIT_USER_ERROR = 1
EXIT_PARSE_ERROR = 2
EXIT_THRESHOLD_HIT = 10   # used by `check` when any rule >= threshold severity


def _add_common_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("input_files", nargs="+", help="TSV file(s) from QRadar CustomRule export")
    p.add_argument("--threshold-ms", type=float, default=10.0,
                   help="Analyze only rules with avg test time >= N ms (default: 10)")
    p.add_argument("--config", type=Path, default=None,
                   help="TOML file with custom thresholds (overrides defaults)")
    p.add_argument("--anonymize", action="store_true",
                   help="Hash rule names/folders/IDs in the output (safe sharing)")
    p.add_argument("--anonymize-seed", type=str, default=None,
                   help="Seed for stable anonymization across runs (compare reports)")
    p.add_argument("-v", "--verbose", action="count", default=0,
                   help="-v for INFO, -vv for DEBUG")


def _setup_logging(verbosity: int) -> None:
    level = logging.WARNING - (verbosity * 10)
    logging.basicConfig(
        level=max(level, logging.DEBUG),
        format="[%(levelname)s] %(message)s",
    )


def _load_thresholds(path: Path | None) -> Thresholds:
    if path is None:
        return DEFAULT
    if not path.exists():
        print(f"[ERROR] config file not found: {path}", file=sys.stderr)
        sys.exit(EXIT_USER_ERROR)
    return Thresholds.from_toml(path)


def _parse(paths: list[str]) -> list:
    missing = [p for p in paths if not Path(p).exists()]
    if missing:
        print(f"[ERROR] file(s) not found: {missing}", file=sys.stderr)
        sys.exit(EXIT_USER_ERROR)
    try:
        return parse_many(paths)
    except ParseError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(EXIT_PARSE_ERROR)


def _filter_threshold(rules: list, threshold_ms: float) -> list:
    return [r for r in rules if r.avg_test_ms >= threshold_ms]


def _apply_anonymization(
    analyzed: list[AnalyzedRule], args: argparse.Namespace
) -> tuple[list[AnalyzedRule], bool]:
    if not args.anonymize:
        return analyzed, False
    secret = derive_secret(args.anonymize_seed)
    return anonymize_analyzed(analyzed, secret), True


def cmd_report(args: argparse.Namespace) -> int:
    _setup_logging(args.verbose)
    t = _load_thresholds(args.config)
    rules = _parse(args.input_files)
    filtered = _filter_threshold(rules, args.threshold_ms)
    logger.info("Rules above %s ms: %d / %d total", args.threshold_ms, len(filtered), len(rules))

    analyzed = analyze(filtered, t)
    analyzed, anonymized = _apply_anonymization(analyzed, args)

    source_label = ", ".join(Path(p).name for p in args.input_files)
    summary = summarize(analyzed, source_label, t)

    if args.format == "html":
        out = html.render(
            analyzed, summary,
            source_label=source_label,
            top_n=args.top,
            threshold_ms=args.threshold_ms,
            anonymized=anonymized,
            thresholds=t,
        )
    elif args.format == "json":
        out = json_renderer.render(analyzed[: args.top], summary, source_label=source_label)
    elif args.format == "csv":
        out = csv_renderer.render(analyzed[: args.top])
    elif args.format == "md":
        out = markdown.render(analyzed, summary, source_label=source_label, top_n=args.top)
    else:  # pragma: no cover — argparse rejects unknown
        print(f"[ERROR] unknown format: {args.format}", file=sys.stderr)
        return EXIT_USER_ERROR

    if args.output:
        out_path = Path(args.output)
    else:
        ext = {"html": "html", "json": "json", "csv": "csv", "md": "md"}[args.format]
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        out_path = Path(f"qradar_rule_profiler_{ts}.{ext}")

    out_path.write_text(out, encoding="utf-8")
    print(f"[OK] Report written to: {out_path}")
    print(f"     Critical : {summary.critical_count}")
    print(f"     High     : {summary.high_count}")
    print(f"     Medium   : {summary.medium_count}")
    return EXIT_OK


def cmd_check(args: argparse.Namespace) -> int:
    _setup_logging(args.verbose)
    t = _load_thresholds(args.config)
    rules = _parse(args.input_files)
    filtered = _filter_threshold(rules, args.threshold_ms)
    analyzed = analyze(filtered, t)

    severity_order = {
        Severity.CRITICAL: 4, Severity.HIGH: 3, Severity.MEDIUM: 2, Severity.LOW: 1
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


def cmd_compare(args: argparse.Namespace) -> int:
    _setup_logging(args.verbose)
    t = _load_thresholds(args.config)
    if len(args.input_files) < 2:
        print("[ERROR] compare requires at least 2 input files", file=sys.stderr)
        return EXIT_USER_ERROR

    rows: list[tuple[str, int, int, int]] = []
    for path in args.input_files:
        rules = _parse([path])
        filtered = _filter_threshold(rules, args.threshold_ms)
        analyzed = analyze(filtered, t)
        summary = summarize(analyzed, path, t)
        rows.append((Path(path).name, summary.critical_count, summary.high_count, summary.medium_count))

    name_w = max(len(r[0]) for r in rows)
    print(f"\n{'Source':<{name_w}}  Critical   High   Medium")
    print("-" * (name_w + 27))
    for name, c, h, m in rows:
        print(f"{name:<{name_w}}  {c:>8}  {h:>5}  {m:>7}")
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qradar-rule-profiler",
        description="Analyze IBM QRadar CRE performance from JMX TSV exports.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # report
    p_report = sub.add_parser("report", help="Generate a report")
    _add_common_args(p_report)
    p_report.add_argument("--format", choices=["html", "json", "csv", "md"], default="html")
    p_report.add_argument("--top", type=int, default=100, help="Top N rules in the report (default: 100)")
    p_report.add_argument("--output", "-o", type=str, default=None, help="Output file path")
    p_report.set_defaults(func=cmd_report)

    # check
    p_check = sub.add_parser("check", help="Exit non-zero if rules exceed a severity (CI gating)")
    _add_common_args(p_check)
    p_check.add_argument("--fail-at", choices=["critical", "high", "medium", "low"],
                         default="critical",
                         help="Severity threshold for non-zero exit (default: critical)")
    p_check.set_defaults(func=cmd_check)

    # compare
    p_cmp = sub.add_parser("compare", help="Compare multiple TSV exports side-by-side")
    _add_common_args(p_cmp)
    p_cmp.set_defaults(func=cmd_compare)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
