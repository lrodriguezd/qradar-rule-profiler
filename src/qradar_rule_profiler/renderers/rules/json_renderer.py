"""JSON renderer — for automation, CI gating, and tool interop."""
from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone

from ... import __version__
from ...rules.models import AnalyzedRule, ReportSummary


def to_dict(analyzed: list[AnalyzedRule], summary: ReportSummary, *, source_label: str) -> dict:
    """Convert results to a serializable dict."""
    return {
        "schema_version": "1",
        "tool_version": __version__,
        "generated_at": datetime.now(tz=timezone.utc).isoformat(),
        "source": source_label,
        "summary": asdict(summary),
        "rules": [
            {
                "rule": asdict(a.rule),
                "recommendation": {
                    "action": a.recommendation.action.value,
                    "severity": a.recommendation.severity.value,
                    "details": list(a.recommendation.details),
                    "qradar_edit_url": a.recommendation.qradar_edit_url,
                },
            }
            for a in analyzed
        ],
    }


def render(
    analyzed: list[AnalyzedRule],
    summary: ReportSummary,
    *,
    source_label: str,
    indent: int = 2,
) -> str:
    return json.dumps(to_dict(analyzed, summary, source_label=source_label), indent=indent, ensure_ascii=False)
