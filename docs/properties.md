# Properties analyzer

Companion to the rules analyzer — focuses on **Custom Properties** (regex extractors) exported from the QRadar Event Collector.

## What it analyzes

The `.tabular` file exported by `getCustomPropertyStats.sh` from the EC. Required columns:

- `TimesCalled`
- `TimesCancelled` ⚠️ — the most important metric
- `AverageNanoSeconds`
- `LongestMatchNanoSeconds`
- `ShortestMatchNanoSeconds`
- `Pattern`
- `MBean` (optional, for name extraction)

## Why TimesCancelled matters

When a property's regex times out, the event is **routed directly to storage bypassing the CRE**. No correlation rule can act on it. This is the silent failure mode behind IBM Docs [38750138](https://www.ibm.com/docs/en/qradar-on-cloud?topic=appliances-expensive-custom-properties-found).

This tool always sorts properties with cancellations **at the top** of the report, regardless of average time.

## Regex anti-patterns detected

| Category | Severity | Example pattern | Why it's bad |
|---|---|---|---|
| `backtracking` | 🔴 CRITICAL | `(.+)+(.+)+` | Catastrophic exponential backtracking |
| `lazy` (1) | 🟡 MEDIUM | `.*?suffix` | Forces backtracking — use `[^delim]+` |
| `lazy` (2+) | 🟠 HIGH | `.*?a.*?b.*?c` | Multiple lazy quants compound the cost |
| `greedy` (3+) | 🟠 HIGH | `.+a.+b.+c` | Multiple unbounded greedy quantifiers |
| `alternation` (5+) | 🟠 HIGH | `(a|b|c|d|e|f)` | Use character class `[abcdef]` |
| `lookaround` | 🟡 MEDIUM | `user=(?=admin)([^\s]+)` | Performance hit on long payloads |
| `length` | 🟢 LOW | `> 150 chars` | Split into multiple properties |
| `anchor` | 🟢 LOW | `[a-z]+` (no `^`/`$`) | Anchors reduce search space |

## Severity thresholds

| Severity | avg_ns | avg_ms |
|---|---|---|
| 🔴 CRITICAL | ≥ 500,000 | ≥ 0.5 ms |
| 🟠 HIGH | ≥ 200,000 | ≥ 0.2 ms |
| 🟡 MEDIUM | ≥ 50,000 | ≥ 0.05 ms |
| 🟢 LOW | < 50,000 | < 0.05 ms |

Override via TOML:

```toml
[properties_thresholds]
critical_ns = 300_000   # stricter than default
high_ns = 100_000
spike_ratio = 15.0
```

```bash
qradar-rule-profiler properties report --config props.toml CustomProperties.tabular
```

## CLI

```bash
# Report (HTML default)
qradar-rule-profiler properties report CustomProperties.tabular

# JSON for automation
qradar-rule-profiler properties report CustomProperties.tabular --format json -o p.json

# CI gating: exits 11 if any property has cancellations
qradar-rule-profiler properties check CustomProperties.tabular

# Compare pre/post optimization
qradar-rule-profiler properties compare before.tabular after.tabular
```

## Anonymization

`--anonymize` hashes the property name and drops the MBean (which may contain hostname/domain). The **regex pattern is preserved** because the analyzer depends on its structure.

```bash
qradar-rule-profiler properties report --anonymize --anonymize-seed mykey \
  CustomProperties.tabular -o public.html
```
