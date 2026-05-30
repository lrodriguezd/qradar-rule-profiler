# Lógica de recomendaciones

El analizador aplica heurísticas en orden de severidad descendente. Las primeras 3 son **mutuamente excluyentes** (cualquiera fija la acción primaria); las siguientes pueden **agregar detalles** independientemente.

## Heurística 1 — DISABLE

> ⚠️ Acción más drástica. Sugiere eliminar la regla.

**Disparador:**
```
avg_test_ms > critical_ms          # ej. > 100 ms
AND fired_count == 0                # nunca ha generado offense
AND total_test_count > 500          # se evaluó suficientes veces
```

**Por qué:** la regla consume CPU pero **nunca aporta valor operacional**. Es seguro deshabilitarla. Verifica con el equipo SOC antes de hacerlo en producción.

## Heurística 2 — REWRITE

**Disparador:**
```
avg_test_ms > critical_ms          # > 100 ms
AND total_test_count > 1000        # alta frecuencia
```

**Por qué:** acumula segundos completos de CPU en una sola regla. Reescribir = colocar condiciones **selectivas y baratas** primero (categoría, log source type, IP) y dejar las costosas (regex, accumulators, references) al final.

## Heurística 3 — OPTIMIZE_BB

**Disparador:**
```
"BB" in rule.name OR "BB" in rule.folder
AND avg_test_ms > medium_ms        # > 20 ms
```

**Por qué:** los Building Blocks son referenciados por **múltiples reglas**. Optimizar el BB tiene efecto multiplicador. Es la mejor relación esfuerzo/impacto.

## Heurística 4 — Spike warning (additive)

**Disparador:**
```
alltime_max_ms > avg * spike_ratio    # default 10×
AND alltime_max_ms > high_ms          # > 50 ms
```

**Significado:** la regla normalmente cuesta poco pero **explota esporádicamente**. Suele indicar:
- Regex `.*pattern.*` con backtracking exponencial sobre payloads grandes.
- Lookups a reference data que **a veces** se evalúan (e.g. ante eventos de tipos raros).
- Llamadas a funciones que dependen del tamaño del payload.

## Heurística 5 — CapacityEPS floor

**Disparador:**
```
0 < capacity_eps < capacity_eps_floor   # default < 500,000
```

**Significado:** esta regla está limitando el EPS máximo del Event Processor. Aunque su `avg` no sea crítico, está siendo un cuello de botella sostenido.

## Heurística 6 — OPTIMIZE

**Disparador:**
```
total_test_count > optimize_min_tests   # > 2000
AND avg_test_ms > medium_ms             # > 20 ms
AND action == MONITOR (no fue capturada antes)
```

**Por qué:** alta frecuencia × tiempo medio = costo sostenido. Agregar filtros más selectivos al inicio reduce los eventos que llegan a las condiciones caras.

## Heurística 7 — High fire count (additive)

**Disparador:**
```
fired_count > 1000
```

**Significado:** la regla genera mucho ruido. Considerar agregar condiciones de supresión o subir umbrales si las alertas son ignoradas operacionalmente.

## Heurística 8 — REVIEW (escalation)

Si la acción quedó como `MONITOR` pero `avg > high_ms`, se escala a `REVIEW`. La regla no califica para acciones específicas pero merece revisión.

## Cómo extender

Agregar una nueva heurística:

1. Edita `src/qradar_rule_profiler/analyzer.py` → función `recommend()`.
2. Agrega tu condición y `details.append(...)`.
3. Si introduce una acción nueva, agrégala al enum `Action` en `models.py` con su color/prioridad.
4. Escribe un test en `tests/test_analyzer.py` con un `Rule` que la dispare.

Ejemplo:

```python
# 10. New: Reference-heavy rule
if rule.name.startswith("Ref-") and avg > t.high_ms:
    if action == Action.MONITOR:
        action = Action.OPTIMIZE
    details.append(
        f"Regla con referencias externas y avg {avg:.1f} ms. "
        "Revisar lookups a reference data y caching."
    )
```
