"""Regex anti-pattern detection.

Inspects a regex pattern (without compiling) and reports patterns that
are known to cause poor performance in the QRadar property engine.
"""
from __future__ import annotations

import re

from ..models import Severity
from .models import RegexIssue

_RE_NESTED_QUANT = re.compile(r"\(.*[+*].*\)[+*?]")
_RE_LAZY = re.compile(r"\.\*\?|\.\+\?")
_RE_GREEDY = re.compile(r"(?<!\[)\.[*+](?!\?)")
_RE_LOOKAROUND = re.compile(r"\(\?[=!<]")


def analyze_regex(pattern: str) -> list[RegexIssue]:
    """Return a list of regex anti-pattern findings."""
    issues: list[RegexIssue] = []
    if not pattern:
        return issues

    # 1. Catastrophic backtracking — nested quantifiers
    if _RE_NESTED_QUANT.search(pattern):
        issues.append(
            RegexIssue(
                severity=Severity.CRITICAL,
                category="backtracking",
                message=(
                    "Possible catastrophic backtracking: nested quantifiers like "
                    "`(.*+)+` or `(.+)*`. Can cause full parser timeout."
                ),
            )
        )

    # 2. Lazy quantifiers
    lazy_count = len(_RE_LAZY.findall(pattern))
    if lazy_count >= 2:
        issues.append(
            RegexIssue(
                severity=Severity.HIGH,
                category="lazy",
                message=(
                    f"Multiple lazy quantifiers (`.*?` / `.+?`): {lazy_count} found. "
                    "Each forces extra backtracking. Use negated character classes "
                    "`[^delimiter]+` instead."
                ),
            )
        )
    elif lazy_count == 1:
        issues.append(
            RegexIssue(
                severity=Severity.MEDIUM,
                category="lazy",
                message=(
                    "Lazy quantifier (`.*?` / `.+?`) detected. Consider replacing "
                    "with a negated class `[^delimiter]+` for better performance."
                ),
            )
        )

    # 3. Unbounded greedy
    greedy_count = len(_RE_GREEDY.findall(pattern))
    if greedy_count >= 3:
        issues.append(
            RegexIssue(
                severity=Severity.HIGH,
                category="greedy",
                message=(
                    f"Multiple unbounded greedy quantifiers (`.*` / `.+`): "
                    f"{greedy_count} found. Reduce scope with anchors or specific "
                    "delimiters."
                ),
            )
        )
    elif greedy_count >= 1:
        issues.append(
            RegexIssue(
                severity=Severity.LOW,
                category="greedy",
                message=(
                    f"`.*` or `.+` without bounds found ({greedy_count}x). "
                    "Consider tightening with anchors or specific character classes."
                ),
            )
        )

    # 4. Heavy alternation
    pipe_count = pattern.count("|")
    if pipe_count >= 5:
        issues.append(
            RegexIssue(
                severity=Severity.HIGH,
                category="alternation",
                message=(
                    f"Heavy alternation: {pipe_count} options with `|`. Consider "
                    "splitting into multiple properties or using a character class."
                ),
            )
        )
    elif pipe_count >= 2:
        issues.append(
            RegexIssue(
                severity=Severity.MEDIUM,
                category="alternation",
                message=(
                    f"Alternation with {pipe_count} options. Order from most to "
                    "least frequent for better performance."
                ),
            )
        )

    # 5. Lookahead / lookbehind
    if _RE_LOOKAROUND.search(pattern):
        issues.append(
            RegexIssue(
                severity=Severity.MEDIUM,
                category="lookaround",
                message=(
                    "Lookahead or lookbehind detected. Valid but can impact "
                    "performance on long payloads. Evaluate if needed."
                ),
            )
        )

    # 6. Very long regex
    if len(pattern) > 150:
        issues.append(
            RegexIssue(
                severity=Severity.LOW,
                category="length",
                message=(
                    f"Long regex ({len(pattern)} chars). Splitting into multiple "
                    "more specific properties improves maintainability and perf."
                ),
            )
        )

    # 7. No anchors
    if (
        not pattern.startswith("^")
        and not pattern.endswith("$")
        and "\\A" not in pattern
        and "\\Z" not in pattern
    ):
        issues.append(
            RegexIssue(
                severity=Severity.LOW,
                category="anchor",
                message=(
                    "No `^` / `$` anchors. Adding anchors when possible reduces "
                    "the regex engine search space."
                ),
            )
        )

    return issues
