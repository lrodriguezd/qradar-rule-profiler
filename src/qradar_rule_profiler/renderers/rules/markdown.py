"""Markdown renderer — for GitHub issues, PR descriptions, wikis."""
from __future__ import annotations

from datetime import datetime, timezone

from ... import __version__
from ...rules.models import AnalyzedRule, ReportSummary


def _escape(text: str) -> str:
    """Escape characters that would break a Markdown table cell."""
    return text.replace("|", "\\|").replace("\n", " ")


def render(
    analyzed: list[AnalyzedRule],
    summary: ReportSummary,
    *,
    source_label: str,
    top_n: int,
) -> str:
    now = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines: list[str] = []
    lines.append(f"# QRadar Rule Profiler — `{source_label}`")
    lines.append("")
    lines.append(f"*Generated {now} by qradar-rule-profiler v{__version__}*")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("|---|---|")
    lines.append(f"| Total rules analyzed | {summary.total_rules:,} |")
    lines.append(f"| 🔴 Critical | **{summary.critical_count}** |")
    lines.append(f"| 🟠 High | {summary.high_count} |")
    lines.append(f"| 🟡 Medium | {summary.medium_count} |")
    lines.append(f"| 🟢 Low | {summary.low_count} |")
    lines.append(f"| Cumulative CPU | {summary.cumulative_cpu_s:.1f} s |")
    lines.append("")
    lines.append(f"## Top {min(top_n, len(analyzed))} rules by avg test time")
    lines.append("")
    lines.append("| # | Rule | Severity | Action | Avg ms | Tests | Fired |")
    lines.append("|---|------|----------|--------|--------|-------|-------|")
    for idx, a in enumerate(analyzed[:top_n], start=1):
        r = a.rule
        rec = a.recommendation
        lines.append(
            f"| {idx} | "
            f"`{_escape(r.name)}`<br><sub>{_escape(r.folder)}</sub> | "
            f"{rec.severity.icon} {rec.severity.value} | "
            f"**{rec.action.value}** | "
            f"{r.avg_test_ms:.1f} | "
            f"{r.total_test_count:,} | "
            f"{r.fired_count:,} |"
        )
    lines.append("")
    lines.append("## Top recommendations")
    lines.append("")
    for idx, a in enumerate(analyzed[: min(10, top_n)], start=1):
        lines.append(f"### {idx}. `{_escape(a.rule.name)}` — {a.recommendation.action.value}")
        for d in a.recommendation.details:
            lines.append(f"- {d}")
        lines.append("")
    return "\n".join(lines)
