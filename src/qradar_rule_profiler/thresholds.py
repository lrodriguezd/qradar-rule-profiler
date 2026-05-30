"""Tunable thresholds used by the analyzer.

All time-based values are in milliseconds. Override via ``Thresholds(...)``
or via the ``--config`` CLI flag (TOML file).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Thresholds:
    """Configurable analyzer thresholds. All times in milliseconds."""

    # Severity buckets (avg_test_ms)
    critical_ms: float = 100.0
    high_ms: float = 50.0
    medium_ms: float = 20.0
    low_ms: float = 10.0

    # Frequency heuristics
    never_fired_min_tests: int = 500
    rewrite_min_tests: int = 1000
    optimize_min_tests: int = 2000

    # CapacityEPS floor — below this, the rule limits the EP
    capacity_eps_floor: float = 500_000

    # Spike detection: alltime_max_ms vs avg_test_ms ratio
    spike_ratio: float = 10.0

    # High-volume offense generator
    high_fired_count: int = 1000

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Thresholds:
        """Build from a dict (e.g., loaded from TOML). Unknown keys are ignored."""
        allowed = {f.name for f in field}  # type: ignore[attr-defined]
        del allowed
        # Build kwargs filtering only known fields:
        valid_keys = set(cls.__dataclass_fields__.keys())
        kwargs = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**kwargs)

    @classmethod
    def from_toml(cls, path: Path) -> Thresholds:
        """Load thresholds from a TOML file. Returns defaults if file missing."""
        try:
            import tomllib  # py>=3.11
        except ImportError:  # py<=3.10 fallback
            import tomli as tomllib  # type: ignore[import-not-found,no-redef]
        with open(path, "rb") as f:
            raw = tomllib.load(f)
        section = raw.get("thresholds", raw)
        return cls.from_dict(section)


# Default singleton — useful for callers that want zero-config behavior.
DEFAULT = Thresholds()
