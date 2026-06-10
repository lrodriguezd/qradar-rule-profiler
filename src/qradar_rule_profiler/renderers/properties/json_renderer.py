"""JSON renderer for the properties domain."""
from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone

from ... import __version__
from ...properties.models import AnalyzedProperty, PropertySummary


def to_dict(
    analyzed: list[AnalyzedProperty],
    summary: PropertySummary,
    *,
    source_label: str,
) -> dict:
    return {
        "schema_version": "1",
        "tool_version": __version__,
        "kind": "properties",
        "generated_at": datetime.now(tz=timezone.utc).isoformat(),
        "source": source_label,
        "summary": asdict(summary),
        "properties": [
            {
                "property": asdict(a.property),
                "recommendation": {
                    "action": a.recommendation.action.value,
                    "severity": a.recommendation.severity.value,
                    "details": list(a.recommendation.details),
                    "regex_issues": [
                        {
                            "severity": r.severity.value,
                            "category": r.category,
                            "message": r.message,
                        }
                        for r in a.recommendation.regex_issues
                    ],
                },
            }
            for a in analyzed
        ],
    }


def render(
    analyzed: list[AnalyzedProperty],
    summary: PropertySummary,
    *,
    source_label: str,
    indent: int = 2,
) -> str:
    return json.dumps(
        to_dict(analyzed, summary, source_label=source_label),
        indent=indent,
        ensure_ascii=False,
    )
