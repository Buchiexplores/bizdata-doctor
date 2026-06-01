"""MCP server: tools, resources, prompts over the shared service layer (PRD §9, §16-21).

The MCP layer is intentionally thin: validate input -> enforce security -> call service ->
return structured output. No business logic lives here.
"""

from __future__ import annotations

import json
import logging

from .. import service
from ..core.constants import BUSINESS_DOMAINS
from ..rules.parser import (
    list_rule_packs,
    load_rule_pack_text,
    validate_rules_file,
)
from .config import MCPConfig
from .security import (
    PathNotAllowedError,
    check_path,
    require_ai,
    require_writes,
    safe_error,
)

logger = logging.getLogger("bizdata_doctor.mcp")

SERVER_DESCRIPTION = (
    "BizDataDoctor is a local-first business data health checker. It scans CSV files and "
    "business datasets to detect data quality issues, duplicates, missing values, invalid "
    "emails, future dates, negative amounts, schema problems, anomalies, and reconciliation "
    "mismatches."
)


def build_server(config: MCPConfig):
    """Construct a FastMCP server bound to ``config``. Imported lazily so core has no MCP dep."""
    from mcp.server.fastmcp import FastMCP

    mcp = FastMCP("bizdata-doctor", instructions=SERVER_DESCRIPTION)

    def _audit(tool: str, **kw) -> None:
        logger.info("mcp_tool_invoked", extra={"tool": tool, "args": kw})

    # ---- Tools -------------------------------------------------------------
    @mcp.tool()
    def scan_dataset(
        source: str,
        business_domain: str = "generic",
        rules_path: str | None = None,
        include_ai_summary: bool = False,
    ) -> dict:
        """Run a full BizDataDoctor health scan on a dataset."""
        _audit("scan_dataset", source=source, business_domain=business_domain)
        try:
            path = check_path(source, config)
            if rules_path:
                check_path(rules_path, config)
            if include_ai_summary:
                require_ai(config)
            if business_domain not in BUSINESS_DOMAINS:
                business_domain = "generic"
            result = service.scan_dataset(
                path,
                business_domain=business_domain,
                rules_path=rules_path,
                include_ai_summary=include_ai_summary and config.enable_ai,
                allow_row_samples=config.allow_row_samples,
                redact=not config.allow_row_samples,
            )
            return result.model_dump(by_alias=True, mode="json")
        except PathNotAllowedError as exc:
            return safe_error("PATH_NOT_ALLOWED", str(exc), "Start the server with --allowed-dir.")
        except PermissionError as exc:
            return safe_error("PERMISSION_DENIED", str(exc), "Enable the required flag.")
        except Exception as exc:  # noqa: BLE001
            return safe_error("SCAN_FAILED", str(exc), "Check the source path and format.")

    @mcp.tool()
    def profile_dataset(source: str, sample_size: int | None = None) -> dict:
        """Generate dataset and column profiles without running all business checks."""
        _audit("profile_dataset", source=source)
        try:
            path = check_path(source, config)
            return {
                "ok": True,
                "dataset_profile": service.profile_source(path, sample=sample_size).model_dump(
                    mode="json"
                ),
            }
        except PathNotAllowedError as exc:
            return safe_error("PATH_NOT_ALLOWED", str(exc), "Start the server with --allowed-dir.")
        except Exception as exc:  # noqa: BLE001
            return safe_error("PROFILE_FAILED", str(exc), "Check the source path and format.")

    @mcp.tool()
    def infer_rules(source: str, business_domain: str = "generic") -> dict:
        """Infer a starter YAML rule file / data contract from a dataset (returns text)."""
        _audit("infer_rules", source=source)
        try:
            path = check_path(source, config)
            yaml_text = service.infer_rules_for_source(path, business_domain=business_domain)
            return {"ok": True, "rules_yaml": yaml_text, "confidence_notes": []}
        except PathNotAllowedError as exc:
            return safe_error("PATH_NOT_ALLOWED", str(exc), "Start the server with --allowed-dir.")
        except Exception as exc:  # noqa: BLE001
            return safe_error("INFER_FAILED", str(exc), "Check the source path and format.")

    @mcp.tool()
    def compare_datasets(
        left_source: str,
        right_source: str,
        left_key: str,
        right_key: str,
        left_amount: str | None = None,
        right_amount: str | None = None,
        amount_tolerance: float = 0.01,
    ) -> dict:
        """Compare two datasets and find reconciliation issues."""
        _audit("compare_datasets", left=left_source, right=right_source)
        try:
            lp = check_path(left_source, config)
            rp = check_path(right_source, config)
            result = service.compare_sources(
                lp,
                rp,
                left_key=left_key,
                right_key=right_key,
                left_amount=left_amount,
                right_amount=right_amount,
                amount_tolerance=amount_tolerance,
            )
            return {"ok": True, **result.model_dump(mode="json")}
        except PathNotAllowedError as exc:
            return safe_error("PATH_NOT_ALLOWED", str(exc), "Start the server with --allowed-dir.")
        except Exception as exc:  # noqa: BLE001
            return safe_error("COMPARE_FAILED", str(exc), "Check keys and source paths.")

    @mcp.tool()
    def explain_issue(
        issue_code: str, business_domain: str = "generic", severity: str = "medium"
    ) -> dict:
        """Explain a specific data quality issue in business-friendly language."""
        _audit("explain_issue", issue_code=issue_code)
        return {
            "ok": True,
            "explanation": f"'{issue_code}' indicates a {severity} data-quality problem in the "
            f"{business_domain} domain.",
            "business_impact": "Unaddressed, it can distort reports, automation, and decisions.",
            "recommended_fix": "Locate affected rows via a scan and clean or backfill them.",
        }

    @mcp.tool()
    def list_rule_packs_tool() -> dict:
        """List built-in business-domain rule packs."""
        return {"ok": True, "rule_packs": list_rule_packs()}

    @mcp.tool()
    def validate_rules_file_tool(rules_path: str) -> dict:
        """Validate a YAML rules file and return errors or warnings."""
        try:
            path = check_path(rules_path, config)
            ok, errors, warnings = validate_rules_file(path)
            return {"ok": True, "valid": ok, "errors": errors, "warnings": warnings}
        except PathNotAllowedError as exc:
            return safe_error("PATH_NOT_ALLOWED", str(exc), "Start the server with --allowed-dir.")

    @mcp.tool()
    def generate_report(
        source: str,
        business_domain: str = "generic",
        rules_path: str | None = None,
        report_format: str = "markdown",
        write_to_file: bool = False,
    ) -> dict:
        """Generate a report; writing to disk requires write tools to be enabled."""
        _audit("generate_report", source=source, write=write_to_file)
        try:
            path = check_path(source, config)
            from ..reports import render

            result = service.scan_dataset(
                path, business_domain=business_domain, rules_path=rules_path
            )
            content = render(result, "md" if report_format == "markdown" else report_format)
            report_path = None
            if write_to_file:
                require_writes(config)
                import os

                base = config.report_dir or os.getcwd()
                report_path = os.path.join(base, f"{result.dataset.name}.report.{report_format}")
                with open(report_path, "w", encoding="utf-8") as fh:
                    fh.write(content)
            return {"ok": True, "report_content": content, "report_path": report_path}
        except PathNotAllowedError as exc:
            return safe_error("PATH_NOT_ALLOWED", str(exc), "Start the server with --allowed-dir.")
        except PermissionError as exc:
            return safe_error("PERMISSION_DENIED", str(exc), "Start with --enable-write-tools.")
        except Exception as exc:  # noqa: BLE001
            return safe_error("REPORT_FAILED", str(exc), "Check the source path and format.")

    # ---- Resources ---------------------------------------------------------
    @mcp.resource("bizdata://rule-packs")
    def rule_packs_resource() -> str:
        return json.dumps(list_rule_packs(), indent=2)

    for _domain in ("ecommerce", "crm", "finance", "inventory"):

        def _make(domain: str):
            @mcp.resource(f"bizdata://rule-packs/{domain}")
            def _pack() -> str:
                return load_rule_pack_text(domain)

            return _pack

        _make(_domain)

    @mcp.resource("bizdata://docs/security")
    def security_docs() -> str:
        return (
            "BizDataDoctor MCP server is read-only by default, restricts file access to "
            "allowlisted directories, blocks path traversal, never executes shell/SQL, and "
            "never sends raw rows to AI providers."
        )

    # ---- Prompts -----------------------------------------------------------
    @mcp.prompt()
    def audit_business_dataset(source: str, business_domain: str = "generic") -> str:
        return (
            f"Please audit the dataset at {source}. First call scan_dataset with "
            f"business_domain={business_domain}. Then summarize the health score, critical "
            f"issues, business impact, and recommended fixes, and state whether the data is "
            f"safe for reporting or AI workflows."
        )

    @mcp.prompt()
    def prepare_data_for_ai_automation(source: str, automation_goal: str) -> str:
        return (
            f"Profile and scan the dataset at {source}. Identify the fields needed for: "
            f"{automation_goal}. Explain the data-quality risks and recommend fixes before automation."
        )

    @mcp.prompt()
    def reconcile_business_exports(
        left_source: str, right_source: str, left_key: str, right_key: str
    ) -> str:
        return (
            f"Call compare_datasets on {left_source} and {right_source} using keys "
            f"{left_key}/{right_key}. Identify mismatches, explain likely causes, and recommend "
            f"cleanup steps."
        )

    return mcp


def _is_loopback(host: str) -> bool:
    return host in ("127.0.0.1", "::1", "localhost")


def serve(
    *,
    transport: str = "stdio",
    host: str = "127.0.0.1",
    port: int = 8765,
    allowed_dirs: list[str] | None = None,
    read_only: bool = True,
    enable_write_tools: bool = False,
    enable_ai: bool = False,
    allow_row_samples: bool = False,
    auth_token: str | None = None,
) -> None:
    config = MCPConfig(
        allowed_dirs=allowed_dirs or [],
        read_only=read_only,
        enable_write_tools=enable_write_tools,
        enable_ai=enable_ai,
        allow_row_samples=allow_row_samples,
        auth_token=auth_token,
    )
    mcp = build_server(config)
    if transport == "http":
        # Require a token whenever bound to a non-loopback interface (PRD S-13).
        if not _is_loopback(host) and not auth_token:
            raise ValueError(
                "Refusing to bind to a non-loopback host without --auth-token. "
                "Provide a token or bind to 127.0.0.1."
            )
        mcp.settings.host = host
        mcp.settings.port = port
        if auth_token:
            run_http_with_auth(mcp, host=host, port=port, token=auth_token)
        else:
            mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")


def run_http_with_auth(mcp, *, host: str, port: int, token: str) -> None:
    """Serve the streamable-HTTP ASGI app behind bearer-token middleware."""
    import uvicorn

    from .http_auth import BearerTokenMiddleware

    app = BearerTokenMiddleware(mcp.streamable_http_app(), token)
    uvicorn.run(app, host=host, port=port, log_level="info")
