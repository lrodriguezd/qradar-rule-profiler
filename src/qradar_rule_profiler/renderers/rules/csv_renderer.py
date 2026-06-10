"""CSV renderer — Excel/LibreOffice friendly flat output."""
from __future__ import annotations

import csv
import io

from ...rules.models import AnalyzedRule

COLUMNS: tuple[str, ...] = (
    "rank",
    "name",
    "folder",
    "rule_id",
    "severity",
    "action",
    "avg_test_ms",
    "max_test_ms",
    "alltime_max_ms",
    "total_test_count",
    "fired_count",
    "total_test_time_s",
    "cumulative_cpu_s",
    "capacity_eps",
    "response_count",
    "is_building_block",
    "recommendation",
)


def render(analyzed: list[AnalyzedRule]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=COLUMNS)
    writer.writeheader()
    for idx, a in enumerate(analyzed, start=1):
        r = a.rule
        rec = a.recommendation
        writer.writerow(
            {
                "rank": idx,
                "name": r.name,
                "folder": r.folder,
                "rule_id": r.rule_id,
                "severity": rec.severity.value,
                "action": rec.action.value,
                "avg_test_ms": f"{r.avg_test_ms:.3f}",
                "max_test_ms": f"{r.max_test_ms:.3f}",
                "alltime_max_ms": f"{r.alltime_max_ms:.3f}",
                "total_test_count": r.total_test_count,
                "fired_count": r.fired_count,
                "total_test_time_s": f"{r.total_test_time_s:.3f}",
                "cumulative_cpu_s": f"{r.cumulative_cpu_s:.3f}",
                "capacity_eps": f"{r.capacity_eps:.0f}",
                "response_count": r.response_count,
                "is_building_block": r.is_building_block,
                "recommendation": " | ".join(rec.details),
            }
        )
    return buf.getvalue()
