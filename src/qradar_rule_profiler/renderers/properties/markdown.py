"""Markdown renderer for the properties domain."""
from __future__ import annotations

from datetime import datetime, timezone

from ... import __version__
from ...properties.models import AnalyzedProperty, PropertySummary


def _escape(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def render(
    analyzed: list[AnalyzedProperty],
    summary: PropertySummary,
    *,
    source_label: str,
    top_n: int,
) -> str:
    now = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines: list[str] = []
    lines.append(f"# QRadar Property Profiler - `{source_label}`")
    lines.append("")
    lines.append(f"*Generated {now} by qradar-rule-profiler v{__version__}*")
    lines.append("")

    if summary.cancelled_count > 0:
        lines.append(
            f"> **ALERT:** {summary.cancelled_count} propert"
            f"{'ies' if summary.cancelled_count != 1 else 'y'} with "
            f"`TimesCancelled > 0`. Events bypass the CRE - see "
            f"[IBM Docs 38750138](https://www.ibm.com/docs/en/qradar-on-cloud?topic=appliances-expensive-custom-properties-found)."
        )
        lines.append("")

    lines.append("## Summary")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("|---|---|")
    lines.append(f"| Total properties analyzed | {summary.total_properties:,} |")
    lines.append(f"| With cancellations (CRE bypass) | **{summary.cancelled_count}** |")
    lines.append(f"| Critical | {summary.critical_count} |")
    lines.append(f"| High | {summary.high_count} |")
    lines.append(f"| Medium | {summary.medium_count} |")
    lines.append(f"| Low | {summary.low_count} |")
    lines.append("")

    lines.append(f"## Top {min(top_n, len(analyzed))} properties")
    lines.append("")
    lines.append("| # | Name | Severity | Action | Avg ms | Calls | Cancelled |")
    lines.append("|---|------|----------|--------|--------|-------|-----------|")
    for idx, a in enumerate(analyzed[:top_n], start=1):
        p = a.property
        rec = a.recommendation
        cancel_disp = (
            f"**{p.times_cancelled:,}** ({p.cancel_pct:.1f}%)"
            if p.has_cancellations
            else "0"
        )
        lines.append(
            f"| {idx} | "
            f"`{_escape(p.name)}` | "
            f"{rec.severity.icon} {rec.severity.value} | "
            f"**{rec.action.value}** | "
            f"{p.avg_ms:.3f} | "
            f"{p.times_called:,} | "
            f"{cancel_disp} |"
        )
    lines.append("")

    lines.append("## Top recommendations")
    lines.append("")
    for idx, a in enumerate(analyzed[: min(10, top_n)], start=1):
        lines.append(f"### {idx}. `{_escape(a.property.name)}` - {a.recommendation.action.value}")
        lines.append("")
        if a.property.pattern:
            lines.append(f"Pattern: `{_escape(a.property.pattern)}`")
            lines.append("")
        for d in a.recommendation.details:
            lines.append(f"- {d}")
        for issue in a.recommendation.regex_issues:
            lines.append(
                f"- *[regex/{issue.category}/{issue.severity.value}]* {issue.message}"
            )
        lines.append("")
    return "\n".join(lines)
