# Cómo exportar las métricas desde QRadar

Para usar `qradar-rule-profiler` necesitas un archivo TSV con las estadísticas de cada regla del Custom Rule Engine. QRadar expone estas métricas vía JMX/MBeans. Hay dos formas de obtenerlas:

## Opción A — Script `getAllCustomRuleStats.sh` (recomendado)

QRadar incluye un helper en `/opt/qradar/support/` que dumpea las estadísticas directamente al stdout en formato TSV.

```bash
# SSH al QRadar Console (o al EP del que quieras las stats)
ssh root@<qradar-console>

# Generar el TSV
cd /opt/qradar/support
./getAllCustomRuleStats.sh > /tmp/CustomRule-$(hostname)-$(date +%Y%m%d).txt

# Copiarlo a tu máquina
scp root@<qradar-console>:/tmp/CustomRule-*.txt ./
```

## Opción B — JMX directo (si el helper no está disponible)

Para versiones antiguas de QRadar, o si quieres consultar un EP remoto:

1. **Admin → System Configuration → Console Settings → JMX**.
2. Habilita el puerto JMX (default `7790`).
3. Conecta con `jconsole` o `jmxterm`:
   ```bash
   java -jar jmxterm.jar -l service:jmx:rmi:///jndi/rmi://<ep-host>:7790/jmxrmi
   ```
4. Navega a `com.q1labs.sem → type=filters`.
5. Exporta los MBean attributes a TSV.

## Columnas esperadas

El parser requiere al menos estas columnas (case-sensitive):

| Columna | Descripción |
|---|---|
| `Name` | Nombre de la regla |
| `Id` | ID interno (link de edición en QRadar) |
| `AllTimeAverageTestTime` | Tiempo promedio de evaluación (segundos) |
| `AllTimeMaximumTestTime` | Pico histórico (segundos) |
| `TotalTestCount` | Total de evaluaciones |
| `FiredCount` | Cuántas veces disparó la regla |

Opcionales (mejoran las recomendaciones si están presentes):

- `MaximumTestTime`, `TotalTestTime`, `CapacityEps`, `AllTimeCapacityEps`, `TotalResponseCount`, `MBean`, `AllTimeMaximumTestTimeTimestamp`.

## Si tu export tiene otro formato

El parser detecta automáticamente:
- Separador `\t` (TAB).
- Encoding UTF-8 con fallback `replace` (no falla por bytes corruptos).
- Filas con `TotalTestCount=0` AND `AllTimeAverageTestTime=0` → se saltan en silencio (regla nunca evaluada).
- Filas malformadas → se loguean a stderr en `WARNING` con número de línea.

Si tu QRadar exporta columnas con nombres distintos, abre un [issue](https://github.com/lrodriguezd/qradar-rule-profiler/issues) con el header del archivo y agregamos soporte.

## Tip: automatizar la captura diaria

```bash
# Cron en el QRadar (recolecta cada 4 horas):
0 */4 * * * /opt/qradar/support/getAllCustomRuleStats.sh \
            > /var/log/qradar-rule-stats/$(date +\%Y\%m\%d-\%H\%M).tsv 2>&1

# Luego con un workflow CI puedes generar reportes y publicarlos:
qradar-rule-profiler report /var/log/qradar-rule-stats/latest.tsv --format html \
  -o /var/www/internal/qradar-health/index.html
```
