"""Optional AI summary with a deterministic templated fallback (PRD F-AI-1, F-AI-3, F-AI-5)."""

from __future__ import annotations

import json
import os

from ..core.models import ScanResult, Status
from .redaction import build_ai_payload

PROMPT = (
    "You are a data-quality analyst. Given this JSON describing a business dataset's health "
    "(schema, score, and detected issues — no raw rows), write a concise, business-friendly "
    "summary: overall verdict, the top risks and their business impact, and recommended fixes. "
    "Do not invent issues beyond the JSON.\n\nJSON:\n{payload}"
)


def templated_summary(result: ScanResult) -> str:
    """Deterministic fallback used whenever AI is disabled/unavailable."""
    hs = result.health_score
    actionable = [f for f in result.findings if f.status in (Status.FAIL, Status.WARN)]
    lines = [f"Overall data health is {hs.status} ({hs.score}/100)."]
    if not actionable:
        lines.append("No data-quality issues were detected.")
        return " ".join(lines)
    top = sorted(actionable, key=lambda f: f.severity.rank, reverse=True)[:3]
    lines.append(f"{len(actionable)} issue(s) found. Top concerns:")
    for f in top:
        lines.append(f"- {f.message} (fix: {f.recommended_fix or 'review'})")
    return "\n".join(lines)


def generate_summary(
    result: ScanResult,
    *,
    enabled: bool,
    allow_row_samples: bool = False,
    provider: str | None = None,
    model: str | None = None,
) -> tuple[str, str | None, str | None]:
    """Return (summary_text, provider_used, model_used).

    Falls back to a deterministic template when AI is disabled, unconfigured, or errors.
    """
    if not enabled:
        return templated_summary(result), None, None

    provider = provider or os.environ.get("BIZDATA_AI_PROVIDER")
    model = model or os.environ.get("BIZDATA_AI_MODEL")
    api_key = os.environ.get("BIZDATA_AI_API_KEY")
    if not (provider and model and api_key):
        return templated_summary(result), None, None

    payload = build_ai_payload(result, allow_row_samples=allow_row_samples)
    try:
        import litellm

        resp = litellm.completion(
            model=model,
            messages=[{"role": "user", "content": PROMPT.format(payload=json.dumps(payload))}],
            api_key=api_key,
            max_tokens=600,
        )
        text = resp["choices"][0]["message"]["content"]
        return text, provider, model
    except Exception:  # noqa: BLE001 - never fail a scan because AI is unavailable
        return templated_summary(result), None, None
