"""HTML renderer using Jinja2 with autoescape (XSS-safe)."""
from __future__ import annotations

from datetime import datetime, timezone

from jinja2 import Environment, PackageLoader, select_autoescape

from ... import __version__
from ...rules.models import AnalyzedRule, ReportSummary
from ...rules.thresholds import DEFAULT, Thresholds


def _env() -> Environment:
    return Environment(
        loader=PackageLoader("qradar_rule_profiler", "templates"),
        autoescape=select_autoescape(["html", "j2", "html.j2"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )


def render(
    analyzed: list[AnalyzedRule],
    summary: ReportSummary,
    *,
    source_label: str,
    top_n: int,
    threshold_ms: float,
    anonymized: bool = False,
    thresholds: Thresholds = DEFAULT,
) -> str:
    """Render the HTML report and return it as a string."""
    template = _env().get_template("report_rules.html.j2")
    return template.render(
        analyzed=analyzed,
        summary=summary,
        source_label=source_label,
        top_n=top_n,
        threshold_ms=threshold_ms,
        anonymized=anonymized,
        thresholds=thresholds,
        version=__version__,
        generated_at=datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    )
