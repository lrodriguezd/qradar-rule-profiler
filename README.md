# qradar-rule-profiler

> Analyze **IBM QRadar** Custom Rule Engine performance — both **Custom Rules** (`.tsv` from `getAllCustomRuleStats.sh`) and **Custom Properties** (`.tabular` from `getCustomPropertyStats.sh`) — from JMX/MBeans exports. Generates ranked reports with optimization recommendations in HTML, JSON, CSV or Markdown.

[![tests](https://github.com/lrodriguezd/qradar-rule-profiler/actions/workflows/test.yml/badge.svg)](https://github.com/lrodriguezd/qradar-rule-profiler/actions/workflows/test.yml)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.9%E2%80%933.13-blue)
![Status](https://img.shields.io/badge/status-beta-yellow)

> ⚠️ **Not affiliated with IBM Corporation.** No support, warranty or maintenance from IBM. See [DISCLAIMER](DISCLAIMER.md).

> **v0.2.0** adds the `properties` domain (Custom Properties / regex extractors). v0.1.x users: existing `report`/`check`/`compare` commands still work as aliases for `rules <subcmd>`. No breaking changes.

---

## ¿Qué resuelve?

Cuando un QRadar Event Processor (EP) muestra throttles, latencia o EPS bajos, **el culpable suele estar en unas pocas reglas costosas del CRE**. Identificarlas requiere:

1. Bajar el TSV de métricas vía JMX/MBeans (`getAllCustomRuleStats.sh` o equivalente).
2. Inspeccionarlo manualmente — fácilmente 5,000+ filas, 12+ columnas.
3. Decidir qué reglas deshabilitar, reescribir, optimizar o monitorear.

`qradar-rule-profiler` automatiza los pasos 2 y 3: parsea el TSV, clasifica cada regla por severidad, aplica reglas heurísticas para producir recomendaciones específicas, y emite un reporte navegable.

---

## Características

- ✅ **4 formatos de salida** — HTML interactivo, JSON para automatización, CSV para Excel, Markdown para GitHub/wikis.
- ✅ **Recomendaciones accionables** — `DISABLE` / `REWRITE` / `OPTIMIZE_BB` / `OPTIMIZE` / `REVIEW` / `MONITOR`, cada una con justificación numérica.
- ✅ **Detección de Building Blocks costosos** — efecto multiplicador sobre todas las reglas que los referencian.
- ✅ **Detección de "expensive but never fired"** — costo de CPU sin valor operacional.
- ✅ **Detección de picos erráticos** (max ≫ avg).
- ✅ **CI gating** — comando `check` con exit code para bloquear deploys si hay reglas críticas.
- ✅ **Multi-EP compare** — diff side-by-side entre exports.
- ✅ **Anonimización** — hashea nombres/folders/IDs para compartir reportes con vendors sin filtrar info sensible.
- ✅ **HTML XSS-safe** — Jinja2 autoescape (la versión original concatenaba HTML).
- ✅ **Umbrales tunables** vía TOML.

---

## Instalación

```bash
# Usuario final (recomendado)
pipx install qradar-rule-profiler

# O en venv
pip install qradar-rule-profiler

# O desde el repo (latest main)
pip install git+https://github.com/lrodriguezd/qradar-rule-profiler.git
```

Requisitos: Python 3.9+.

---

## Quickstart

### 1. Exportar las métricas desde QRadar

```bash
# En la consola QRadar (SSH):
cd /opt/qradar/support
./getAllCustomRuleStats.sh > CustomRule-$(hostname)-$(date +%Y%m%d).txt

# Cópialo a tu máquina:
scp root@<qradar>:CustomRule-*.txt ./
```

Más detalles en [`docs/how-to-export.md`](docs/how-to-export.md).

### 2. Generar el reporte

```bash
# HTML interactivo (default)
qradar-rule-profiler report CustomRule-*.txt

# JSON para CI / automatización
qradar-rule-profiler report CustomRule.txt --format json -o rules.json

# Markdown para pegar en un issue/PR
qradar-rule-profiler report CustomRule.txt --format md -o rules.md

# Anonimizado para compartir
qradar-rule-profiler report CustomRule.txt --anonymize -o public-report.html
```

### 3. Usarlo en CI (gating de deploy)

```bash
# Exit code 10 si hay alguna regla crítica
qradar-rule-profiler check CustomRule.txt --fail-at critical

# Útil en GitHub Actions / GitLab CI:
- name: Block deploy if any rule >100ms
  run: qradar-rule-profiler check exports/latest.txt --fail-at critical
```

### 4. Comparar dos exports (pre/post optimización)

```bash
qradar-rule-profiler compare \
  exports/before-optimization.txt \
  exports/after-optimization.txt
```

Salida:

```
Source                              Critical   High   Medium
-------------------------------------------------------------
before-optimization.txt                   12     34       58
after-optimization.txt                     1      8       42
```

---

## Subcomandos

```
qradar-rule-profiler rules      <report|check|compare> <file.tsv> ...
qradar-rule-profiler properties <report|check|compare> <file.tabular> ...

# Backward compat (operate on rules):
qradar-rule-profiler <report|check|compare> <file.tsv> ...
```

| Dominio | Input | Comandos |
|---|---|---|
| `rules` | `.tsv` from `getAllCustomRuleStats.sh` (EP) | `report`, `check`, `compare` |
| `properties` | `.tabular` from `getCustomPropertyStats.sh` (EC) | `report`, `check`, `compare` |

Each subcommand: `report` (HTML/JSON/CSV/Markdown), `check` (CI gating with exit codes), `compare` (multi-export side-by-side).

Pasa `--help` a cualquiera para ver las opciones completas.

---

## Properties (Custom Properties analyzer)

When QRadar shows the **"expensive custom properties found"** warning ([IBM Docs 38750138](https://www.ibm.com/docs/en/qradar-on-cloud?topic=appliances-expensive-custom-properties-found)), this tool helps you find them:

```bash
# Get the .tabular from the EC:
cd /opt/qradar/support
./getCustomPropertyStats.sh > CustomProperties-$(hostname)-$(date +%Y%m%d).tabular

# Then analyze it:
qradar-rule-profiler properties report CustomProperties-*.tabular
```

What it detects:

- 🔴 **Cancellations** (`TimesCancelled > 0`) — properties causing the regex engine to time out, which **routes events directly to storage bypassing the CRE** (silent data loss). Always top priority.
- 🔴 **Catastrophic backtracking** patterns (`(.+)+`, nested quantifiers).
- 🟠 **Lazy quantifiers** (`.*?`) — flagged with suggestions to use `[^delim]+` instead.
- 🟠 **Heavy alternation** (`a|b|c|d|e|f` — suggest character classes).
- 🟡 **Lookaround**, missing anchors, overly long regex.
- 🔴 **High CPU per evaluation** combined with high call volume.

CI gating for properties:

```bash
# Exit code 11 if ANY property has cancellations (CRE bypass)
qradar-rule-profiler properties check CustomProperties.tabular
```

---

## Severidades y acciones

| Severidad | Umbral (avg test time) | Descripción |
|---|---|---|
| 🔴 CRITICAL | ≥ 100 ms | Impacto severo en throughput del EP |
| 🟠 HIGH | 50–100 ms | Visible en CapacityEPS |
| 🟡 MEDIUM | 20–50 ms | Vigilar evolución |
| 🟢 LOW | < 20 ms | Rango aceptable |

| Acción | Disparador heurístico | Recomendación |
|---|---|---|
| **DISABLE** | `avg>100ms` AND `fired==0` AND `tested>500` | Deshabilitar — puro costo de CPU sin valor |
| **REWRITE** | `avg>100ms` AND `tested>1000` | Refactorizar la lógica |
| **OPTIMIZE_BB** | Building Block AND `avg>20ms` | Impacto amplificado al resto del CRE |
| **OPTIMIZE** | `tested>2000` AND `avg>20ms` | Agregar filtros selectivos al inicio |
| **REVIEW** | `avg>50ms` sin otro hit | Analizar en próximo ciclo |
| **MONITOR** | resto | Aceptable, seguir vigilando |

Umbrales y heurísticas son configurables vía TOML (ver [`docs/thresholds.md`](docs/thresholds.md)).

---

## Tunear umbrales

```toml
# config.toml
[thresholds]
critical_ms = 80     # más estricto que el default 100
high_ms = 40
optimize_min_tests = 1500
spike_ratio = 5.0
```

```bash
qradar-rule-profiler report --config config.toml CustomRule.txt
```

---

## Anonimización para compartir reportes

Cuando quieras compartir un reporte con un vendor, comunidad o en un PR público:

```bash
qradar-rule-profiler report CustomRule.txt --anonymize -o public.html
# Cada rule.name, folder y rule_id se reemplaza por un hash estable:
#   "Detect privileged escalation" → "rule-a8f7c3d291"
#   "Threat/APT-detection"          → "folder-b1e2..."
```

Con `--anonymize-seed <s>` los hashes son **estables entre runs** — útil para comparar dos reportes anonimizados.

---

## Salida JSON (schema_version 1)

```json
{
  "schema_version": "1",
  "tool_version": "0.1.0",
  "generated_at": "2026-05-30T00:53:33+00:00",
  "source": "CustomRule.txt",
  "summary": {
    "total_rules": 4823,
    "critical_count": 12,
    "high_count": 34,
    "medium_count": 158,
    "low_count": 4619,
    "cumulative_cpu_s": 38421.5
  },
  "rules": [
    {
      "rule": { "name": "...", "folder": "...", "avg_test_ms": 152.3, ... },
      "recommendation": {
        "action": "REWRITE",
        "severity": "CRITICAL",
        "details": ["..."],
        "qradar_edit_url": "/console/do/sem/editrule?...&ruleId=12345"
      }
    }
  ]
}
```

---

## Desarrollo

```bash
git clone https://github.com/lrodriguezd/qradar-rule-profiler.git
cd qradar-rule-profiler
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Tests
pytest

# Lint
ruff check src tests

# Probar con el sample TSV incluido
qradar-rule-profiler report tests/fixtures/sample.tsv
```

Cobertura actual: **86%** sobre 480 líneas.

---

## Estructura del proyecto

```
qradar-rule-profiler/
├── pyproject.toml
├── README.md
├── LICENSE                            # GPL-3.0
├── DISCLAIMER.md                      # no IBM affiliation
├── .gitignore                         # bloquea .tsv/.csv reales
├── .github/workflows/test.yml         # CI matrix py3.9-3.13
├── src/qradar_rule_profiler/
│   ├── __init__.py
│   ├── __main__.py                    # python -m qradar_rule_profiler
│   ├── cli.py                         # argparse + subcomandos
│   ├── models.py                      # dataclasses Rule / Recommendation
│   ├── thresholds.py                  # config tunable
│   ├── parser.py                      # TSV → Rule[]
│   ├── analyzer.py                    # severidad + recomendaciones
│   ├── anonymizer.py                  # HMAC-SHA256 aliasing
│   ├── renderers/
│   │   ├── html.py                    # Jinja2 (autoescape)
│   │   ├── json_renderer.py
│   │   ├── csv_renderer.py
│   │   └── markdown.py
│   └── templates/report.html.j2
├── tests/                             # pytest, 33 tests, 86% cobertura
├── examples/
│   ├── sample_input.tsv
│   ├── sample_report.html
│   └── sample_report.md
└── docs/
    ├── how-to-export.md
    ├── thresholds.md
    └── recommendations.md
```

---

## Contribuciones

Bienvenidas. Antes de un PR:

1. `pytest` y `ruff check` deben pasar.
2. Agrega tests para cualquier nueva regla heurística en `analyzer.py`.
3. **No commitees `.tsv` con datos reales** — el `.gitignore` los bloquea, pero revisa `git status` antes de empujar.

---

## Licencia

GPL v3 — ver [LICENSE](LICENSE).

## Disclaimer

Sin afiliación ni soporte de IBM Corporation. Ver [DISCLAIMER](DISCLAIMER.md).
