"""CSV renderer for the properties domain."""
from __future__ import annotations

import csv
import io

from ...properties.models import AnalyzedProperty

COLUMNS: tuple[str, ...] = (
    "rank",
    "name",
    "severity",
    "action",
    "avg_ms",
    "avg_ns",
    "max_ms",
    "min_ms",
    "times_called",
    "times_cancelled",
    "cancel_pct",
    "variance_ratio",
    "source_file",
    "pattern",
    "regex_issues_count",
    "regex_issues",
    "recommendation",
)


def render(analyzed: list[AnalyzedProperty]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=COLUMNS)
    writer.writeheader()
    for idx, a in enumerate(analyzed, start=1):
        p = a.property
        rec = a.recommendation
        writer.writerow(
            {
                "rank": idx,
                "name": p.name,
                "severity": rec.severity.value,
                "action": rec.action.value,
                "avg_ms": f"{p.avg_ms:.4f}",
                "avg_ns": f"{p.avg_ns:.0f}",
                "max_ms": f"{p.max_ms:.4f}",
                "min_ms": f"{p.min_ms:.4f}",
                "times_called": p.times_called,
                "times_cancelled": p.times_cancelled,
                "cancel_pct": f"{p.cancel_pct:.2f}",
                "variance_ratio": f"{p.variance_ratio:.2f}",
                "source_file": p.source_file,
                "pattern": p.pattern,
                "regex_issues_count": len(rec.regex_issues),
                "regex_issues": " | ".join(
                    f"[{r.severity.value}/{r.category}] {r.message}" for r in rec.regex_issues
                ),
                "recommendation": " | ".join(rec.details),
            }
        )
    return buf.getvalue()
