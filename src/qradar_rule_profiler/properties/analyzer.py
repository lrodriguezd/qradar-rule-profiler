"""Severity classification and recommendation engine for properties."""
from __future__ import annotations

from collections.abc import Iterable

from ..models import Action, Severity
from .models import AnalyzedProperty, Property, PropertyRecommendation, PropertySummary
from .regex_analyzer import analyze_regex
from .thresholds import DEFAULT, PropertyThresholds


def classify_severity(avg_ns: float, t: PropertyThresholds = DEFAULT) -> Severity:
    """Map an average nanoseconds value to a :class:`Severity` bucket."""
    if avg_ns >= t.critical_ns:
        return Severity.CRITICAL
    if avg_ns >= t.high_ns:
        return Severity.HIGH
    if avg_ns >= t.medium_ns:
        return Severity.MEDIUM
    return Severity.LOW


def recommend(prop: Property, t: PropertyThresholds = DEFAULT) -> PropertyRecommendation:
    """Produce a :class:`PropertyRecommendation` for a single property."""
    details: list[str] = []
    action: Action = Action.MONITOR
    avg_ms = prop.avg_ms

    regex_issues = analyze_regex(prop.pattern)

    # 1. Cancellations - top priority (events bypass CRE = silent data loss)
    if prop.has_cancellations:
        action = Action.DISABLE
        details.append(
            f"{prop.times_cancelled:,} cancellations "
            f"({prop.cancel_pct:.1f}% of executions). The regex engine is timing "
            f"out - events are being routed directly to storage without passing "
            f"through the CRE (silent data loss; see IBM Docs 38750138). "
            f"Disable immediately until the regex is rewritten."
        )

    # 2. Critical + high volume -> rewrite
    elif prop.avg_ns >= t.critical_ns and prop.times_called > t.rewrite_min_calls:
        action = Action.REWRITE
        cpu_per_sec = (prop.avg_ns * t.reference_eps) / 1e9
        details.append(
            f"Avg {avg_ms:.3f} ms x {prop.times_called:,} calls. "
            f"Approx CPU at {t.reference_eps} EPS: {cpu_per_sec:.2f} s/s on this property alone. "
            "Rewrite the regex with more efficient patterns (see suggestions)."
        )

    # 3. Critical + low calls -> review (might explode when volume grows)
    elif prop.avg_ns >= t.critical_ns and prop.times_called < t.review_max_calls:
        action = Action.REVIEW
        details.append(
            f"High per-evaluation cost ({avg_ms:.3f} ms) but few calls "
            f"({prop.times_called}). If the matching event volume grows, the impact "
            "will be significant. Narrow the scope by log source or category."
        )

    # 4. High band -> optimize
    elif prop.avg_ns >= t.high_ns:
        action = Action.OPTIMIZE
        details.append(
            f"Elevated evaluation time ({avg_ms:.3f} ms avg). Review the regex "
            "pattern and apply the suggestions below."
        )

    # 5. Spike detection (additive)
    if prop.variance_ratio > t.spike_ratio and prop.max_ns > t.high_ns:
        details.append(
            f"Peak {prop.max_ms:.3f} ms vs avg {avg_ms:.3f} ms "
            f"(ratio {prop.variance_ratio:.0f}x). Unstable behavior on specific "
            "payloads - likely catastrophic backtracking on some events."
        )

    # 6. Escalate MONITOR -> REVIEW for medium-band
    if action == Action.MONITOR and prop.avg_ns >= t.medium_ns:
        action = Action.REVIEW

    # 7. Default placeholder
    if not details and not regex_issues:
        details.append(
            "Within acceptable range. Continue monitoring if the system shows "
            "performance degradation."
        )

    severity = classify_severity(prop.avg_ns, t)
    return PropertyRecommendation(
        action=action,
        severity=severity,
        details=details,
        regex_issues=regex_issues,
    )


def analyze(
    props: Iterable[Property], t: PropertyThresholds = DEFAULT
) -> list[AnalyzedProperty]:
    """Analyze and sort: cancellations first, then by avg_ns desc."""
    out = [
        AnalyzedProperty(property=p, recommendation=recommend(p, t)) for p in props
    ]
    out.sort(key=lambda a: (not a.property.has_cancellations, -a.property.avg_ns))
    return out


def summarize(
    analyzed: list[AnalyzedProperty],
    source_label: str,
    t: PropertyThresholds = DEFAULT,
) -> PropertySummary:
    critical = sum(1 for a in analyzed if a.recommendation.severity == Severity.CRITICAL)
    high = sum(1 for a in analyzed if a.recommendation.severity == Severity.HIGH)
    medium = sum(1 for a in analyzed if a.recommendation.severity == Severity.MEDIUM)
    low = sum(1 for a in analyzed if a.recommendation.severity == Severity.LOW)
    cancelled = sum(1 for a in analyzed if a.property.has_cancellations)
    del t
    return PropertySummary(
        total_properties=len(analyzed),
        critical_count=critical,
        high_count=high,
        medium_count=medium,
        low_count=low,
        cancelled_count=cancelled,
        source_label=source_label,
    )
