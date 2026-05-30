# Umbrales tunables

Los umbrales y heurísticas del analizador son configurables vía un archivo TOML.

## Defaults

```python
critical_ms              = 100.0    # avg test time para clasificar CRITICAL
high_ms                  =  50.0    # HIGH
medium_ms                =  20.0    # MEDIUM
low_ms                   =  10.0    # LOW (purely cosmetic — debajo todo es LOW)

never_fired_min_tests    =    500   # mínimo tested para considerar "expensive but never fires"
rewrite_min_tests        =   1000   # mínimo tested para REWRITE
optimize_min_tests       =   2000   # mínimo tested para OPTIMIZE

capacity_eps_floor       = 500_000  # CapacityEPS bajo este valor → flag
spike_ratio              =   10.0   # alltime_max / avg → spike warning
high_fired_count         =   1000   # disparos para flag de "high alert volume"
```

## Sobreescribir desde TOML

```toml
# config.toml
[thresholds]
critical_ms = 80
high_ms = 40
medium_ms = 15
optimize_min_tests = 1500
capacity_eps_floor = 750_000
```

Uso:

```bash
qradar-rule-profiler report --config config.toml CustomRule.txt
qradar-rule-profiler check --config config.toml CustomRule.txt --fail-at high
```

## Cuándo bajar los umbrales

Bajar (más estricto):
- **EP saturado** — quieres detectar reglas que ya impactan.
- **Política interna estricta** — p.ej. ninguna regla puede pasar de 50ms.
- **Auditoría/compliance** que exige optimización proactiva.

Subir (más permisivo):
- **Entorno con headroom** — el EP corre cómodo, solo te importan las outliers extremas.
- **EPs con alto EPS** — algunas reglas costosas son aceptables si el sistema escala.

## Cuándo bajar `never_fired_min_tests`

El default `500` es conservador para evitar deshabilitar reglas nuevas que apenas se están evaluando. Bájalo si tu EP procesa muchísimos eventos y quieres detectar reglas inútiles más rápido (e.g. `100`).

## Cuándo subir `spike_ratio`

Default `10.0` (avg=5ms, max=50ms → flag). Súbelo si tienes muchos picos legítimos (e.g. reglas de threat hunting que cargan listas) para evitar ruido.
