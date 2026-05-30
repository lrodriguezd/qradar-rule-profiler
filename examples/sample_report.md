# QRadar Rule Profiler — `sample.tsv`

*Generated 2026-05-30 00:54:21 UTC by qradar-rule-profiler v0.1.0*

## Summary

| Metric | Value |
|---|---|
| Total rules analyzed | 5 |
| 🔴 Critical | **2** |
| 🟠 High | 1 |
| 🟡 Medium | 1 |
| 🟢 Low | 1 |
| Cumulative CPU | 5136.0 s |

## Top 5 rules by avg test time

| # | Rule | Severity | Action | Avg ms | Tests | Fired |
|---|------|----------|--------|--------|-------|-------|
| 1 | `Rule with regex never fires`<br><sub>Anomaly</sub> | 🔴 CRITICAL | **DISABLE** | 150.0 | 5,000 | 0 |
| 2 | `Critical with offenses`<br><sub>Threat</sub> | 🔴 CRITICAL | **REWRITE** | 120.0 | 7,000 | 2,500 |
| 3 | `Expensive BB used by 30 rules`<br><sub>BB</sub> | 🟠 HIGH | **OPTIMIZE_BB** | 60.0 | 8,500 | 120 |
| 4 | `High volume rule`<br><sub>Authentication</sub> | 🟡 MEDIUM | **OPTIMIZE** | 25.0 | 120,000 | 450 |
| 5 | `Spiky rule`<br><sub>Network</sub> | 🟢 LOW | **MONITOR** | 12.0 | 3,000 | 5 |

## Top recommendations

### 1. `Rule with regex never fires` — DISABLE
- Consumes 150.0 ms per evaluation but has NEVER fired (5,000 evaluations, 0 offenses). Pure CPU cost with no operational value.
- CapacityEPS=350,000 caps the EP below 500,000 EPS. Optimize to grow headroom.

### 2. `Critical with offenses` — REWRITE
- Avg 120.0 ms × 7,000 evaluations = 840.0 s of CPU on this single rule. Rewrite by placing simple conditions (IP, port, category) BEFORE complex ones (regex, accumulators, references).
- CapacityEPS=300,000 caps the EP below 500,000 EPS. Optimize to grow headroom.
- Fired 2,500 times. If the alert volume is excessive, add suppression conditions or adjust thresholds.

### 3. `Expensive BB used by 30 rules` — OPTIMIZE_BB
- This is a Building Block referenced by multiple rules. Optimizing it improves performance of every rule that uses it. Simplify classification logic and condition order.
- CapacityEPS=450,000 caps the EP below 500,000 EPS. Optimize to grow headroom.

### 4. `High volume rule` — OPTIMIZE
- Historic peak 300 ms vs avg 25.0 ms (ratio 12×). Indicates unstable behavior — review for regex or lookups that activate sporadically.
- High evaluation frequency (120,000). Add more selective filters at the start of the rule to reduce how many events reach the costly conditions.

### 5. `Spiky rule` — MONITOR
- Historic peak 500 ms vs avg 12.0 ms (ratio 42×). Indicates unstable behavior — review for regex or lookups that activate sporadically.
