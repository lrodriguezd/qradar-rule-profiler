"""Severity classification and recommendation engine."""
from __future__ import annotations

from collections.abc import Iterable

from ..models import Action, Severity
from .models import AnalyzedRule, Recommendation, ReportSummary, Rule
from .thresholds import DEFAULT, Thresholds


def classify_severity(avg_ms: float, t: Thresholds = DEFAULT) -> Severity:
    """Map an average test time (ms) to a :class:`Severity` bucket."""
    if avg_ms >= t.critical_ms:
        return Severity.CRITICAL
    if avg_ms >= t.high_ms:
        return Severity.HIGH
    if avg_ms >= t.medium_ms:
        return Severity.MEDIUM
    return Severity.LOW


def _qradar_url(rule_id: str) -> str | None:
    if not rule_id:
        return None
    return (
        f"/console/do/sem/editrule?appName=Sem&pageId=EditRule&ruleId={rule_id}"
    )


def recommend(rule: Rule, t: Thresholds = DEFAULT) -> Recommendation:
    """Produce a structured :class:`Recommendation` for one rule."""
    details: list[str] = []
    action: Action = Action.MONITOR

    avg = rule.avg_test_ms
    cumulative_s = rule.cumulative_cpu_s

    # 1. Expensive but never fires
    if (
        avg > t.critical_ms
        and rule.fired_count == 0
        and rule.total_test_count > t.never_fired_min_tests
    ):
        action = Action.DISABLE
        details.append(
            f"Consumes {avg:.1f} ms per evaluation but has NEVER fired "
            f"({rule.total_test_count:,} evaluations, 0 offenses). "
            f"Pure CPU cost with no operational value."
        )

    # 2. Critical with high volume
    elif avg > t.critical_ms and rule.total_test_count > t.rewrite_min_tests:
        action = Action.REWRITE
        details.append(
            f"Avg {avg:.1f} ms x {rule.total_test_count:,} evaluations = "
            f"{cumulative_s:.1f} s of CPU on this single rule. "
            f"Rewrite by placing simple conditions (IP, port, category) "
            f"BEFORE complex ones (regex, accumulators, references)."
        )

    # 3. Costly Building Block (affects every rule that references it)
    elif rule.is_building_block and avg > t.medium_ms:
        action = Action.OPTIMIZE_BB
        details.append(
            "This is a Building Block referenced by multiple rules. "
            "Optimizing it improves performance of every rule that uses it. "
            "Simplify classification logic and condition order."
        )

    # 4. Erratic spikes (max >> avg)
    if (
        rule.alltime_max_ms > avg * t.spike_ratio
        and rule.alltime_max_ms > t.high_ms
    ):
        ratio = rule.alltime_max_ms / max(avg, 0.001)
        details.append(
            f"Historic peak {rule.alltime_max_ms:.0f} ms vs avg {avg:.1f} ms "
            f"(ratio {ratio:.0f}x). Indicates unstable behavior - review for "
            f"regex or lookups that activate sporadically."
        )

    # 5. Low CapacityEPS — rule is throttling the EP
    if 0 < rule.capacity_eps < t.capacity_eps_floor:
        details.append(
            f"CapacityEPS={rule.capacity_eps:,.0f} caps the EP below "
            f"{t.capacity_eps_floor:,.0f} EPS. Optimize to grow headroom."
        )

    # 6. High frequency + medium time → optimize
    if (
        rule.total_test_count > t.optimize_min_tests
        and avg > t.medium_ms
        and action == Action.MONITOR
    ):
        action = Action.OPTIMIZE
        details.append(
            f"High evaluation frequency ({rule.total_test_count:,}). "
            f"Add more selective filters at the start of the rule to reduce "
            f"how many events reach the costly conditions."
        )

    # 7. Generates many offenses
    if rule.fired_count > t.high_fired_count:
        details.append(
            f"Fired {rule.fired_count:,} times. If the alert volume is "
            f"excessive, add suppression conditions or adjust thresholds."
        )

    # 8. Fallback action escalation
    if action == Action.MONITOR and avg > t.high_ms:
        action = Action.REVIEW

    # 9. Default fillers when no specific finding
    if not details:
        if avg > t.medium_ms:
            details.append(
                "Elevated evaluation time. Review condition order; place the "
                "most selective filters first."
            )
        else:
            details.append(
                "Within acceptable range. Continue monitoring if the system "
                "shows performance degradation."
            )

    severity = classify_severity(avg, t)
    return Recommendation(
        action=action,
        severity=severity,
        details=details,
        qradar_edit_url=_qradar_url(rule.rule_id),
    )


def analyze(rules: Iterable[Rule], t: Thresholds = DEFAULT) -> list[AnalyzedRule]:
    """Run :func:`recommend` on each rule, returning sorted-by-avg results."""
    out = [AnalyzedRule(rule=r, recommendation=recommend(r, t)) for r in rules]
    out.sort(key=lambda a: a.rule.avg_test_ms, reverse=True)
    return out


def summarize(
    analyzed: list[AnalyzedRule],
    source_label: str,
    t: Thresholds = DEFAULT,
) -> ReportSummary:
    """Build a :class:`ReportSummary` from analyzed results."""
    critical = sum(1 for a in analyzed if a.recommendation.severity == Severity.CRITICAL)
    high = sum(1 for a in analyzed if a.recommendation.severity == Severity.HIGH)
    medium = sum(1 for a in analyzed if a.recommendation.severity == Severity.MEDIUM)
    low = sum(1 for a in analyzed if a.recommendation.severity == Severity.LOW)
    cpu_s = sum(a.rule.total_test_time_s for a in analyzed)
    del t  # currently unused but kept for future thresholds-aware aggregations
    return ReportSummary(
        total_rules=len(analyzed),
        critical_count=critical,
        high_count=high,
        medium_count=medium,
        low_count=low,
        cumulative_cpu_s=cpu_s,
        source_label=source_label,
    )
