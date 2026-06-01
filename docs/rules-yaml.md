# YAML Rules

Rules are declarative, version-controllable, and validated against a versioned schema. Unknown keys
are rejected (typo protection).

```yaml
schema_version: "1.0"
dataset: orders
business_domain: ecommerce
primary_key: order_id
thresholds:
  max_null_percentage: 0.05
  max_duplicate_percentage: 0.0
columns:
  order_id:      { type: string, required: true, unique: true }
  customer_id:   { type: string, required: true }
  customer_email:{ type: email,  required: false }
  order_total:   { type: number, required: true, min: 0 }
  order_date:    { type: date,   required: true, no_future_dates: true }
  status:        { type: string, allowed_values: [pending, paid, refunded, cancelled] }
business_rules:
  - name: paid_orders_must_have_payment_id
    when:  { column: status, equals: paid }
    then:  { column: payment_id, required: true }
    severity: critical
```

## Column rule fields

`type` (`string|number|integer|email|phone|url|date|boolean|currency`), `required`, `unique`,
`min`, `max`, `allowed_values`, `no_future_dates`, `regex`.

## Use rules

```bash
bizdata-doctor validate orders.csv --rules orders.rules.yml
```

## Built-in domain packs

`generic`, `ecommerce`, `crm`, `finance`, `inventory` — select with `-d <domain>` (no file needed),
or read them from the MCP resource `bizdata://rule-packs/<domain>`.

## Infer a starter contract

```bash
bizdata-doctor infer orders.csv -d ecommerce -o orders.rules.yml
```
