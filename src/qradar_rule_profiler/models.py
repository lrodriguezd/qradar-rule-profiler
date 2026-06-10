"""Shared models (Severity, Action enums) used by both rules and properties domains."""
from __future__ import annotations

from enum import Enum


class Severity(str, Enum):
    """Severity buckets based on average evaluation time."""

    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

    @property
    def color(self) -> str:
        return {
            Severity.CRITICAL: "#dc2626",
            Severity.HIGH: "#ea580c",
            Severity.MEDIUM: "#ca8a04",
            Severity.LOW: "#16a34a",
        }[self]

    @property
    def icon(self) -> str:
        return {
            Severity.CRITICAL: "🔴",
            Severity.HIGH: "🟠",
            Severity.MEDIUM: "🟡",
            Severity.LOW: "🟢",
        }[self]


class Action(str, Enum):
    """Recommended action. Shared between rules and properties domains."""

    DISABLE = "DISABLE"
    REWRITE = "REWRITE"
    OPTIMIZE_BB = "OPTIMIZE_BB"
    OPTIMIZE = "OPTIMIZE"
    REVIEW = "REVIEW"
    MONITOR = "MONITOR"

    @property
    def priority(self) -> int:
        """Lower is more urgent."""
        return {
            Action.DISABLE: 1,
            Action.REWRITE: 1,
            Action.OPTIMIZE_BB: 2,
            Action.OPTIMIZE: 2,
            Action.REVIEW: 3,
            Action.MONITOR: 4,
        }[self]

    @property
    def color(self) -> str:
        return {
            Action.DISABLE: "#dc2626",
            Action.REWRITE: "#9333ea",
            Action.OPTIMIZE_BB: "#ea580c",
            Action.OPTIMIZE: "#d97706",
            Action.REVIEW: "#2563eb",
            Action.MONITOR: "#16a34a",
        }[self]
