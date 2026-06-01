"""JUnit XML output so CI test reporters can ingest results (PRD F-OUT, A-5).

Each check that produced an actionable finding becomes a failing test case.
"""

from __future__ import annotations

from xml.sax.saxutils import escape

from ..core.models import ScanResult, Status


def render_junit(result: ScanResult) -> str:
    actionable = [f for f in result.findings if f.status in (Status.FAIL, Status.WARN)]
    failures = len(actionable)
    cases: list[str] = []
    for f in actionable:
        name = escape(f"{f.id}:{f.column or 'dataset'}")
        msg = escape(f.message)
        cases.append(
            f'    <testcase classname="{escape(f.dimension.value)}" name="{name}">\n'
            f'      <failure message="{msg}" type="{f.severity.value}">{msg}</failure>\n'
            f"    </testcase>"
        )
    if not actionable:
        cases.append('    <testcase classname="bizdata-doctor" name="data_health"/>')
    suite_name = escape(result.dataset.name)
    body = "\n".join(cases)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<testsuite name="bizdata-doctor:{suite_name}" tests="{max(failures, 1)}" '
        f'failures="{failures}" errors="0">\n{body}\n</testsuite>\n'
    )
