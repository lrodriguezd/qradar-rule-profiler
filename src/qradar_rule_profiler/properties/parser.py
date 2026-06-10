"""Parser for QRadar Custom Property `.tabular` exports.

Validates the presence of required columns and emits structured warnings
for malformed rows. Times are kept in nanoseconds (raw QRadar format).
"""
from __future__ import annotations

import csv
import logging
from collections.abc import Iterable
from pathlib import Path

from .models import Property

logger = logging.getLogger(__name__)


REQUIRED_COLUMNS: tuple[str, ...] = (
    "TimesCalled",
    "AverageNanoSeconds",
    "LongestMatchNanoSeconds",
    "ShortestMatchNanoSeconds",
    "Pattern",
)


class ParseError(Exception):
    """Raised when the .tabular file is structurally invalid."""


def _to_float(row: dict[str, str], key: str, default: float = 0.0) -> float:
    val = row.get(key)
    if val is None or val.strip() == "":
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        logger.debug("Non-numeric value %r in column %s - using %s", val, key, default)
        return default


def _to_int(row: dict[str, str], key: str, default: int = 0) -> int:
    val = row.get(key)
    if val is None or val.strip() == "":
        return default
    try:
        return int(float(val))
    except (ValueError, TypeError):
        logger.debug("Non-integer value %r in column %s - using %s", val, key, default)
        return default


def _extract_name(mbean: str) -> str:
    """Pull ``name="..."`` from a JMX MBean ObjectName string."""
    if 'name="' not in mbean:
        return ""
    return mbean.split('name="', 1)[1].rstrip('"')


def _validate_columns(headers: Iterable[str]) -> None:
    missing = [c for c in REQUIRED_COLUMNS if c not in headers]
    if missing:
        raise ParseError(
            f"Tabular is missing required columns: {missing}. "
            f"Found columns: {list(headers)}"
        )


def parse_tabular(path: str | Path) -> list[Property]:
    """Parse a single .tabular file into a list of :class:`Property` records.

    Properties with zero calls and zero average time are skipped.
    Malformed rows are logged at WARNING level but never abort parsing.
    """
    path = Path(path)
    props: list[Property] = []
    skipped = 0

    with path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        if not reader.fieldnames:
            raise ParseError(f"{path} appears to be empty or has no header.")
        _validate_columns(reader.fieldnames)

        for line_no, row in enumerate(reader, start=2):
            try:
                times_called = _to_int(row, "TimesCalled")
                avg_ns = _to_float(row, "AverageNanoSeconds")
                if times_called == 0 and avg_ns == 0:
                    continue

                mbean = row.get("MBean", "")
                prop = Property(
                    name=_extract_name(mbean) or mbean or "(unnamed)",
                    pattern=row.get("Pattern", "").strip(),
                    mbean=mbean,
                    times_called=times_called,
                    times_cancelled=_to_int(row, "TimesCancelled"),
                    avg_ns=avg_ns,
                    max_ns=_to_float(row, "LongestMatchNanoSeconds"),
                    min_ns=_to_float(row, "ShortestMatchNanoSeconds"),
                    source_file=path.name,
                )
                props.append(prop)
            except (KeyError, ValueError) as exc:
                skipped += 1
                logger.warning("Skipped malformed row at line %d of %s: %s", line_no, path, exc)

    if skipped:
        logger.warning("Skipped %d malformed rows in %s", skipped, path)
    logger.info("Parsed %d properties from %s", len(props), path)
    return props


def parse_many(paths: Iterable[str | Path]) -> list[Property]:
    out: list[Property] = []
    for p in paths:
        out.extend(parse_tabular(p))
    return out
