# Checks & Dimensions

Every check has a **stable id** of the form `<dimension>.<check>` and a default severity. One check
failing never aborts a scan (fault isolation) — it is reported as an `error` finding.

| Dimension | Example checks |
|---|---|
| **completeness** | `null_rate`, `empty_column`, `empty_rows`, `required_column_missing` |
| **validity** | `invalid_email`, `invalid_url`, `invalid_phone`, `invalid_date`, `out_of_range`, `invalid_enum`, `unexpected_negative` |
| **uniqueness** | `duplicate_key`, `duplicate_rows`, `duplicate_id` |
| **consistency** | `inconsistent_casing`, `business_rule.<name>` |
| **timeliness** | `future_dates`, `stale_data` |
| **integrity** | `date_order` (and cross-dataset via `compare`) |
| **anomaly** | `volume_change`, `score_regression` (baseline) |
| **schema_drift** | `columns_added`, `columns_removed`, `type_changed` (baseline) |
| **privacy** | `sensitive_column`, `pii_column` |

## Health score

A transparent, deterministic 0–100 score. Each actionable finding deducts points scaled by severity
and the share of rows affected (warnings count at half weight); deductions are capped at 100.

| Band | Score |
|---|---|
| Excellent | 90–100 |
| Good | 80–89 |
| Needs Attention | 70–79 |
| Risky | 50–69 |
| Unsafe | 0–49 |

The JSON report includes an itemized `deductions[]` list so the score is fully explainable.

## List the catalog

```bash
bizdata-doctor rules list
```
