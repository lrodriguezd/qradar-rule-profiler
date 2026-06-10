"""Tunable thresholds for the properties analyzer (times in nanoseconds)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class PropertyThresholds:
    """Configurable analyzer thresholds for custom properties.

    All time-based values are in nanoseconds (consistent with the
    raw QRadar JMX export format).
    """

    # Severity buckets (avg_ns)
    critical_ns: float = 500_000.0   # > 0.5 ms
    high_ns: float = 200_000.0       # > 0.2 ms
    medium_ns: float = 50_000.0      # > 0.05 ms
    low_ns: float = 20_000.0         # > 0.02 ms

    # Frequency heuristics
    rewrite_min_calls: int = 1000    # min times_called for REWRITE action
    review_max_calls: int = 100      # below this, prefer REVIEW over OPTIMIZE

    # Spike detection
    spike_ratio: float = 20.0        # max_ns / avg_ns

    # Reference EPS for CPU impact calculations
    reference_eps: int = 1000

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PropertyThresholds:
        valid_keys = set(cls.__dataclass_fields__.keys())
        kwargs = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**kwargs)

    @classmethod
    def from_toml(cls, path: Path) -> PropertyThresholds:
        try:
            import tomllib
        except ImportError:  # py<=3.10 fallback
            import tomli as tomllib  # type: ignore[import-not-found,no-redef]
        with open(path, "rb") as f:
            raw = tomllib.load(f)
        section = raw.get("properties_thresholds") or raw.get("thresholds", raw)
        return cls.from_dict(section)


DEFAULT = PropertyThresholds()
