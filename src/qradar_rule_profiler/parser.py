"""TSV parser for QRadar CustomRule JMX/MBeans exports.

Validates the presence of required columns and emits structured warnings
for malformed rows. Times are normalized to milliseconds.
"""
from __future__ import annotations

import csv
import logging
from collections.abc import Iterable
from pathlib import Path

from .models import Rule

logger = logging.getLogger(__name__)


REQUIRED_COLUMNS: tuple[str, ...] = (
    "Name",
    "Id",
    "AllTimeAverageTestTime",
    "AllTimeMaximumTestTime",
    "TotalTestCount",
    "FiredCount",
)


class ParseError(Exception):
    """Raised when the TSV is structurally invalid (missing columns, empty, etc.)."""


def _to_float(row: dict[str, str], key: str, default: float = 0.0) -> float:
    val = row.get(key)
    if val is None or val.strip() == "":
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        logger.debug("Non-numeric value %r in column %s — using %s", val, key, default)
        return default


def _to_int(row: dict[str, str], key: str, default: int = 0) -> int:
    val = row.get(key)
    if val is None or val.strip() == "":
        return default
    try:
        return int(float(val))
    except (ValueError, TypeError):
        logger.debug("Non-integer value %r in column %s — using %s", val, key, default)
        return default


def _extract_folder(mbean: str) -> str:
    """Pull ``folder=...`` from a JMX MBean ObjectName string."""
    if "folder=" not in mbean:
        return ""
    return mbean.split("folder=", 1)[1].split(",", 1)[0]


def _validate_columns(headers: Iterable[str]) -> None:
    missing = [c for c in REQUIRED_COLUMNS if c not in headers]
    if missing:
        raise ParseError(
            f"TSV is missing required columns: {missing}. "
            f"Found columns: {list(headers)}"
        )


def parse_tsv(path: str | Path) -> list[Rule]:
    """Parse a single TSV file into a list of :class:`Rule` records.

    Rules with zero evaluations and zero average time are skipped.
    Malformed rows are logged at WARNING level but never abort parsing.
    """
    path = Path(path)
    rules: list[Rule] = []
    skipped = 0

    with path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        if not reader.fieldnames:
            raise ParseError(f"{path} appears to be empty or has no header.")
        _validate_columns(reader.fieldnames)

        for line_no, row in enumerate(reader, start=2):
            try:
                avg_test_ms = _to_float(row, "AllTimeAverageTestTime") * 1000.0
                max_test_ms = _to_float(row, "AllTimeMaximumTestTime") * 1000.0
                total_test = _to_int(row, "TotalTestCount")
                if total_test == 0 and avg_test_ms == 0:
                    # No evaluations at all — skip silently.
                    continue

                mbean = row.get("MBean", "")
                rule = Rule(
                    name=row.get("Name", "").strip(),
                    folder=_extract_folder(mbean),
                    rule_id=row.get("Id", "").strip(),
                    avg_test_ms=avg_test_ms,
                    max_test_ms=max_test_ms,
                    alltime_max_ms=max_test_ms,
                    fired_count=_to_int(row, "FiredCount"),
                    total_test_count=total_test,
                    total_test_time_s=_to_float(row, "TotalTestTime"),
                    capacity_eps=_to_float(row, "CapacityEps"),
                    alltime_capacity_eps=_to_float(row, "AllTimeCapacityEps"),
                    response_count=_to_int(row, "TotalResponseCount"),
                    max_test_timestamp=row.get("AllTimeMaximumTestTimeTimestamp", ""),
                    mbean=mbean,
                )
                rules.append(rule)
            except (KeyError, ValueError) as exc:
                skipped += 1
                logger.warning("Skipped malformed row at line %d of %s: %s", line_no, path, exc)

    if skipped:
        logger.warning("Skipped %d malformed rows in %s", skipped, path)
    logger.info("Parsed %d rules from %s", len(rules), path)
    return rules


def parse_many(paths: Iterable[str | Path]) -> list[Rule]:
    """Parse multiple TSV files and concatenate the results."""
    out: list[Rule] = []
    for p in paths:
        out.extend(parse_tsv(p))
    return out
