# QRadar Property Profiler - `sample.tabular`

*Generated 2026-06-10 17:51:23 UTC by qradar-rule-profiler v0.2.0*

> **ALERT:** 1 property with `TimesCancelled > 0`. Events bypass the CRE - see [IBM Docs 38750138](https://www.ibm.com/docs/en/qradar-on-cloud?topic=appliances-expensive-custom-properties-found).

## Summary

| Metric | Value |
|---|---|
| Total properties analyzed | 5 |
| With cancellations (CRE bypass) | **1** |
| Critical | 1 |
| High | 1 |
| Medium | 2 |
| Low | 1 |

## Top 5 properties

| # | Name | Severity | Action | Avg ms | Calls | Cancelled |
|---|------|----------|--------|--------|-------|-----------|
| 1 | `catastrophic-regex` | 🔴 CRITICAL | **DISABLE** | 0.850 | 10,000 | **150** (1.5%) |
| 2 | `lazy-quantifier-prop` | 🟠 HIGH | **OPTIMIZE** | 0.300 | 30,000 | 0 |
| 3 | `heavy-alternation` | 🟡 MEDIUM | **REVIEW** | 0.120 | 80,000 | 0 |
| 4 | `lookahead-prop` | 🟡 MEDIUM | **REVIEW** | 0.060 | 5,000 | 0 |
| 5 | `long-regex` | 🟢 LOW | **MONITOR** | 0.040 | 2,000 | 0 |

## Top recommendations

### 1. `catastrophic-regex` - DISABLE

Pattern: `(.+)+(.+)+`

- 150 cancellations (1.5% of executions). The regex engine is timing out - events are being routed directly to storage without passing through the CRE (silent data loss; see IBM Docs 38750138). Disable immediately until the regex is rewritten.
- *[regex/backtracking/CRITICAL]* Possible catastrophic backtracking: nested quantifiers like `(.*+)+` or `(.+)*`. Can cause full parser timeout.
- *[regex/greedy/LOW]* `.*` or `.+` without bounds found (2x). Consider tightening with anchors or specific character classes.
- *[regex/anchor/LOW]* No `^` / `$` anchors. Adding anchors when possible reduces the regex engine search space.

### 2. `lazy-quantifier-prop` - OPTIMIZE

Pattern: `.*?action=.*?source=.*?`

- Elevated evaluation time (0.300 ms avg). Review the regex pattern and apply the suggestions below.
- *[regex/lazy/HIGH]* Multiple lazy quantifiers (`.*?` / `.+?`): 3 found. Each forces extra backtracking. Use negated character classes `[^delimiter]+` instead.
- *[regex/anchor/LOW]* No `^` / `$` anchors. Adding anchors when possible reduces the regex engine search space.

### 3. `heavy-alternation` - REVIEW

Pattern: `(error\|warn\|info\|debug\|trace\|fatal\|alert\|critical)`

- *[regex/alternation/HIGH]* Heavy alternation: 7 options with `|`. Consider splitting into multiple properties or using a character class.
- *[regex/anchor/LOW]* No `^` / `$` anchors. Adding anchors when possible reduces the regex engine search space.

### 4. `lookahead-prop` - REVIEW

Pattern: `user=(?=admin)([^\s]+)`

- *[regex/lookaround/MEDIUM]* Lookahead or lookbehind detected. Valid but can impact performance on long payloads. Evaluate if needed.
- *[regex/anchor/LOW]* No `^` / `$` anchors. Adding anchors when possible reduces the regex engine search space.

### 5. `long-regex` - MONITOR

Pattern: `this.is.a.very.long.regex.pattern.that.exceeds.one.hundred.and.fifty.characters.in.total.length.so.it.should.trigger.the.length.warning.according.to.the.analyzer.rules.bla.bla`

- *[regex/length/LOW]* Long regex (175 chars). Splitting into multiple more specific properties improves maintainability and perf.
- *[regex/anchor/LOW]* No `^` / `$` anchors. Adding anchors when possible reduces the regex engine search space.
