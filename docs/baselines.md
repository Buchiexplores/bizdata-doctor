# Baselines & Drift

A **baseline** is a saved JSON scan result. Comparing a fresh scan against it surfaces change over
time — ideal for scheduled monitoring (nightly warehouse scans) and catching upstream schema changes.

## Save a baseline

```bash
bizdata-doctor doctor orders.csv -f json -o baseline.json
```

## Scan against it

```bash
bizdata-doctor doctor orders.csv --baseline baseline.json
```

Drift is emitted as ordinary findings, so it flows through scoring, reports, and the gate:

| Finding | Meaning | Severity |
|---|---|---|
| `schema_drift.columns_added` | New column vs baseline | medium (warn) |
| `schema_drift.columns_removed` | Column disappeared | high (fail) |
| `schema_drift.type_changed` | Column's inferred type changed | high (fail) |
| `anomaly.volume_change` | Row count moved beyond tolerance (default 20%) | medium (warn) |
| `anomaly.score_regression` | Health score dropped vs baseline | low (warn) |

## Scheduled monitoring pattern

```bash
# nightly: scan, compare to yesterday, then roll the baseline forward
bizdata-doctor doctor "$SRC" --baseline baseline.json --fail-on high -f json -o today.json
cp today.json baseline.json
```
