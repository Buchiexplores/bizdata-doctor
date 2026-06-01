# CI / Integration

## GitHub Action

```yaml
- uses: okyke/bizdata-doctor-action@v1
  with:
    source: data/orders.csv
    business-domain: ecommerce
    fail-on: critical
    sarif-file: bizdata-doctor.sarif
```

The action installs the tool, runs a scan, uploads SARIF to code scanning, and fails the job on the
configured gate.

## Pre-commit hook

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/okyke/bizdata-doctor
    rev: v0.1.0
    hooks:
      - id: bizdata-doctor
        args: ["--fail-on", "critical"]
```

## GitLab CI

```yaml
data-health:
  image: python:3.12-slim
  script:
    - pip install bizdata-doctor
    - bizdata-doctor doctor data/orders.csv -d ecommerce --fail-on critical -f junit -o report.xml
  artifacts:
    reports:
      junit: report.xml
```

## Jenkins

```groovy
sh 'pip install bizdata-doctor'
sh 'bizdata-doctor doctor data/orders.csv --fail-on high -f junit -o report.xml'
junit 'report.xml'
```

## Docker

```bash
docker run --rm -v "$(pwd):/data" okyke/bizdata-doctor doctor /data/orders.csv -d ecommerce
```

## Output formats for tooling

- **JSON** — versioned `$schema`, fully diffable.
- **SARIF 2.1.0** — GitHub code scanning / any SARIF viewer.
- **JUnit XML** — CI test reporters.
