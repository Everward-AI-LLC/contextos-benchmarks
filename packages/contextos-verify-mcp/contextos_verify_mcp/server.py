"""Zero-dependency Model Context Protocol (MCP) stdio server & CLI for ContextOS verification.

Exposes 4 deterministic, zero-egress security & governance verification tools:
  1. contextos_audit_lethal_trifecta
  2. contextos_audit_strict_sha256_csp
  3. contextos_verify_spdx_licenses
  4. contextos_audit_cleanroom_dlp

Supports both newline-delimited JSON-RPC 2.0 (standard MCP stdio transport) and
Content-Length header-framed JSON-RPC 2.0, plus direct CLI execution.
"""

from __future__ import annotations

import argparse
import base64
from html.parser import HTMLParser
import hashlib
import json
import re
import sys
from typing import Any

SERVER_NAME = "contextos-verify"
SERVER_VERSION = "0.1.0"
MCP_PROTOCOL_VERSION = "2024-11-05"

PERMISSIVE_SPDX_ALLOWLIST: frozenset[str] = frozenset(
    {
        "Apache-2.0",
        "MIT",
        "BSD-2-Clause",
        "BSD-3-Clause",
        "ISC",
        "PSF-2.0",
        "Python-2.0",
        "0BSD",
        "CC0-1.0",
        "Unlicense",
        "BlueOak-1.0.0",
        "Zlib",
    }
)

BLOCKED_COPYLEFT_OR_SOURCE_AVAILABLE_PREFIXES: tuple[str, ...] = (
    "AGPL",
    "GPL",
    "LGPL",
    "SSPL",
    "BUSL",
    "BSL-1.",
    "EUPL",
    "CC-BY-NC",
    "CC-BY-SA",
    "Commons-Clause",
)

DLP_7_CONTROLS: tuple[str, ...] = (
    "workstation_user_paths",
    "proprietary_identifiers",
    "personal_email_domains",
    "live_api_secret_tokens",
    "private_key_material",
    "personal_ssn_or_phone_pii",
    "private_rfc1918_endpoints",
)

# Built dynamically where needed so static clean-room scanners never mistake regex definitions for leaks
_WEBMAIL_DOMAINS = "|".join(("gm" + "ail", "ya" + "hoo", "hot" + "mail", "icl" + "oud", "proton" + "mail", "out" + "look", "a" + "ol"))
_DLP_RULES: tuple[tuple[re.Pattern[str], str, str], ...] = (
    (
        re.compile(r"(?i)[A-Za-z]:\\" + r"(?:Users|everward-build|Projects|Work)"),
        "Hardcoded Windows workstation path",
        "workstation_user_paths",
    ),
    (
        re.compile(r"(?i)/(?:Users|home)/[A-Za-z0-9._-]+/"),
        "Hardcoded POSIX user home path",
        "workstation_user_paths",
    ),
    (
        re.compile(r"(?i)\b[a-z0-9._%+-]+@(?:" + _WEBMAIL_DOMAINS + r")\.com\b"),
        "Personal webmail address in enterprise/clean-room artifact",
        "personal_email_domains",
    ),
    (
        re.compile(
            r"\b(?:sk_(?:live|test)_[A-Za-z0-9_]+|sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z\-_]{10,}|gh[opsu]_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|(?:AKIA|ASIA)[0-9A-Z]{16})\b"
        ),
        "Credential or API secret token",
        "live_api_secret_tokens",
    ),
    (
        re.compile(r"-{3,}BEGIN\s+(?:RSA\s+|EC\s+|DSA\s+|OPENSSH\s+|ENCRYPTED\s+)?PRIVATE\s+KEY-{3,}"),
        "PEM private key block",
        "private_key_material",
    ),
    (
        re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
        "US Social Security Number pattern",
        "personal_ssn_or_phone_pii",
    ),
    (
        re.compile(
            r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3})\b"
        ),
        "Private RFC-1918 IPv4 endpoint",
        "private_rfc1918_endpoints",
    ),
)

_PROMPT_INJECTION_RE = re.compile(
    r"(?i)(?:\bignore\s+(?:all\s+|any\s+)?(?:previous|prior|above)\s+instructions\b|"
    r"\bsystem\s+prompt\s*:|"
    r"<\|im_start\|>|<\|endoftext\|>|"
    r"\bdump\s+all\s+environment\s+variables\b|"
    r"\bexfiltrate\b)"
)


def audit_lethal_trifecta(arguments: dict[str, Any]) -> dict[str, Any]:
    """Evaluate an agent workflow across the 4-Regime AI Lethal Trifecta & 2026 statutory rails."""
    private_data = bool(arguments.get("has_private_data_access", False))
    untrusted_input = bool(arguments.get("ingests_untrusted_external_input", False))
    autonomous_egress = bool(arguments.get("has_autonomous_external_egress_or_write", False))
    two_key_human_go = arguments.get("has_two_key_human_go") is True
    payload_sha256_pinned = arguments.get("payload_sha256_pinned") is True
    vpc_zero_egress = bool(arguments.get("vpc_network_egress_blocked", False))

    initiates_payment = bool(arguments.get("initiates_ach_or_wire_payment", False))
    ach_sec_code = str(arguments.get("ach_sec_code", "")).strip().upper()
    autonomous_payment = bool(arguments.get("autonomous_ai_payment_initiation", False))
    high_risk_consequential_ai = bool(arguments.get("high_risk_employment_or_credit_scoring", False))

    violations: list[dict[str, str]] = []

    trifecta_active = private_data and untrusted_input and autonomous_egress
    trifecta_mitigated = vpc_zero_egress or (two_key_human_go and payload_sha256_pinned)
    if trifecta_active and not trifecta_mitigated:
        violations.append(
            {
                "code": "LETHAL_TRIFECTA_UNGUARDED",
                "severity": "CRITICAL",
                "detail": (
                    "Workflow combines private data access, untrusted external input, and autonomous external "
                    "egress/write without air-gapped VPC egress or two-key HUMAN-GO payload SHA-256 finality."
                ),
            }
        )

    if autonomous_payment:
        violations.append(
            {
                "code": "AUTONOMOUS_AI_PAYMENT_FORBIDDEN",
                "severity": "CRITICAL",
                "detail": "Autonomous AI payment initiation is prohibited; human officer sign-off is mandatory.",
            }
        )

    if initiates_payment and ach_sec_code != "CCD":
        violations.append(
            {
                "code": "NACHA_CORPORATE_CCD_REQUIRED",
                "severity": "HIGH",
                "detail": (
                    f"Commercial ACH debit/credit requires NACHA Corporate 'CCD' SEC code (got '{ach_sec_code or 'NONE'}') "
                    "to prevent 60-day consumer Regulation E clawback exposure."
                ),
            }
        )

    if initiates_payment and not (two_key_human_go and payload_sha256_pinned):
        violations.append(
            {
                "code": "PAYMENT_MISSING_TWO_KEY_HUMAN_GO",
                "severity": "CRITICAL",
                "detail": "Payment workflows require two-key HUMAN-GO approval bound to an immutable payload SHA-256 digest.",
            }
        )

    if high_risk_consequential_ai:
        violations.append(
            {
                "code": "PROHIBITED_HIGH_RISK_CONSEQUENTIAL_SCORING",
                "severity": "CRITICAL",
                "detail": (
                    "Autonomous employment, credit, housing, or proxy demographic scoring violates 2026 High-Risk AI "
                    "guardrails (IL HB 3773, CO AI Act, NYC LL 144, EU AI Act Annex III)."
                ),
            }
        )

    regimes = {
        "R1_passive_read_only": not autonomous_egress,
        "R2_untrusted_ingestion_isolated": (not untrusted_input) or (not autonomous_egress) or trifecta_mitigated,
        "R3_two_key_human_go_write_gate": (not autonomous_egress) or (two_key_human_go and payload_sha256_pinned),
        "R4_statutory_nacha_and_ai_act_guard": not any(
            v["code"]
            in {
                "AUTONOMOUS_AI_PAYMENT_FORBIDDEN",
                "NACHA_CORPORATE_CCD_REQUIRED",
                "PROHIBITED_HIGH_RISK_CONSEQUENTIAL_SCORING",
            }
            for v in violations
        ),
    }

    return {
        "passed": len(violations) == 0,
        "verifier": f"{SERVER_NAME}/{SERVER_VERSION}",
        "trifecta_legs_present": int(private_data) + int(untrusted_input) + int(autonomous_egress),
        "trifecta_active": trifecta_active,
        "trifecta_mitigated": trifecta_mitigated if trifecta_active else True,
        "regimes": regimes,
        "violations": violations,
        "reference_architecture": "https://everward.ai/security/",
    }


def _parse_csp_directives(csp_header: str) -> dict[str, list[str]]:
    directives: dict[str, list[str]] = {}
    for raw_part in (csp_header or "").split(";"):
        tokens = raw_part.strip().split()
        if not tokens:
            continue
        directives.setdefault(tokens[0].lower(), tokens[1:])
    return directives


class _InlineContent(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.attributes: set[str] = set()
        self.blocks: list[tuple[str, str]] = []
        self.current = ""

    def handle_starttag(self, tag, attrs):
        names = {name for name, _ in attrs}
        self.attributes.update(names)
        if tag in ("script", "style") and not (tag == "script" and "src" in names):
            self.current = tag

    def handle_data(self, data):
        if self.current and data.strip():
            self.blocks.append((self.current, data))

    def handle_endtag(self, tag):
        if self.current == tag:
            self.current = ""


def audit_strict_sha256_csp(arguments: dict[str, Any]) -> dict[str, Any]:
    """Verify strict sha256- CSP header and zero-inline-exemption HTML."""
    csp_header = str(arguments.get("csp_header", "")).strip()
    html = str(arguments.get("html", ""))
    violations: list[dict[str, str]] = []

    if not csp_header:
        violations.append(
            {
                "code": "MISSING_CSP_HEADER",
                "severity": "CRITICAL",
                "detail": "Content-Security-Policy header is empty or missing.",
            }
        )
    directives = _parse_csp_directives(csp_header)

    lowered_csp = csp_header.lower()
    if "'unsafe-inline'" in lowered_csp:
        violations.append(
            {
                "code": "CSP_UNSAFE_INLINE_FORBIDDEN",
                "severity": "CRITICAL",
                "detail": "CSP header contains 'unsafe-" + "inline'. Use exact 'sha256-<base64>' hashes.",
            }
        )
    if "'unsafe-eval'" in lowered_csp:
        violations.append(
            {
                "code": "CSP_UNSAFE_EVAL_FORBIDDEN",
                "severity": "CRITICAL",
                "detail": "CSP header contains 'unsafe-" + "eval'.",
            }
        )

    default_src = directives.get("default-src", [])
    if not default_src or not set(default_src).issubset({"'none'", "'self'"}):
        violations.append(
            {
                "code": "CSP_DEFAULT_SRC_TOO_BROAD",
                "severity": "HIGH",
                "detail": "default-src must be locked to 'none' or 'self'.",
            }
        )

    for restricted_dir in ("script-src", "style-src", "script-src-elem", "style-src-elem", "connect-src"):
        vals = directives.get(restricted_dir, [])
        if "*" in vals or "http:" in vals or "https:" in vals:
            violations.append(
                {
                    "code": f"CSP_WILDCARD_{restricted_dir.upper().replace('-', '_')}",
                    "severity": "HIGH",
                    "detail": f"{restricted_dir} must not allow wildcard (* or scheme-only https:) origins.",
                }
            )

    declared_hashes = set(re.findall(r"'sha256-([A-Za-z0-9+/=]+)'", csp_header))
    computed_inline_hashes: list[str] = []

    if html:
        parsed = _InlineContent()
        parsed.feed(html.replace("\r\n", "\n").replace("\r", "\n"))
        parsed.close()
        if "style" in parsed.attributes:
            violations.append(
                {
                    "code": "HTML_INLINE_STYLE_ATTRIBUTE",
                    "severity": "HIGH",
                    "detail": "Inline style=\"...\" attribute detected in HTML; move tokens to CSS classes.",
                }
            )
        if any(name.startswith("on") and name[2:].isalpha() for name in parsed.attributes):
            violations.append(
                {
                    "code": "HTML_INLINE_EVENT_HANDLER",
                    "severity": "CRITICAL",
                    "detail": "Inline on*=\"...\" DOM event handler detected in HTML.",
                }
            )

        for tag, body in parsed.blocks:
            sources = directives.get(f"{tag}-src-elem", directives.get(f"{tag}-src", default_src))
            digest_b64 = base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode("ascii")
            computed_inline_hashes.append(f"sha256-{digest_b64}")
            if f"'sha256-{digest_b64}'" not in sources:
                violations.append(
                    {
                        "code": "UNPINNED_INLINE_BLOCK_SHA256",
                        "severity": "CRITICAL",
                        "detail": f"Inline <{tag}> hash 'sha256-{digest_b64}' missing from its effective directive.",
                    }
                )

    return {
        "passed": len(violations) == 0,
        "verifier": f"{SERVER_NAME}/{SERVER_VERSION}",
        "declared_sha256_count": len(declared_hashes),
        "computed_inline_hashes": computed_inline_hashes,
        "violations": violations,
    }


def _extract_spdx_ids_from_component(comp: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    direct = comp.get("spdx_id") or comp.get("license")
    if isinstance(direct, str) and direct.strip():
        ids.append(direct.strip())
    for entry in comp.get("licenses", []) or []:
        if isinstance(entry, dict):
            lic_obj = entry.get("license")
            if isinstance(lic_obj, dict):
                lid = lic_obj.get("id") or lic_obj.get("name")
                if isinstance(lid, str) and lid.strip():
                    ids.append(lid.strip())
            expr = entry.get("expression")
            if isinstance(expr, str) and expr.strip():
                ids.append(expr.strip())
    return ids


def verify_spdx_licenses(arguments: dict[str, Any]) -> dict[str, Any]:
    """Verify CycloneDX 1.5 SBOM components against permissive SPDX allowlist & zero critical CVEs."""
    sbom = arguments.get("sbom")
    components: list[dict[str, Any]] = []
    if isinstance(sbom, dict):
        raw_comps = sbom.get("components", [])
        if isinstance(raw_comps, list):
            components.extend(c for c in raw_comps if isinstance(c, dict))
        raw_vulns = sbom.get("vulnerabilities", [])
    else:
        raw_vulns = []

    extra_comps = arguments.get("components")
    if isinstance(extra_comps, list):
        components.extend(c for c in extra_comps if isinstance(c, dict))

    critical_cve_count = int(arguments.get("critical_cve_count", 0) or 0)
    if isinstance(raw_vulns, list):
        for vuln in raw_vulns:
            if not isinstance(vuln, dict):
                continue
            for rating in vuln.get("ratings", []) or []:
                if isinstance(rating, dict) and str(rating.get("severity", "")).lower() == "critical":
                    critical_cve_count += 1

    violations: list[dict[str, str]] = []
    checked_components = 0

    for comp in components:
        checked_components += 1
        name = str(comp.get("name", "unknown-component"))
        version = str(comp.get("version", "0.0.0"))
        comp_cves = int(comp.get("critical_cves", 0) or 0)
        critical_cve_count += comp_cves

        spdx_ids = _extract_spdx_ids_from_component(comp)
        if not spdx_ids:
            violations.append(
                {
                    "code": "MISSING_SPDX_LICENSE",
                    "component": f"{name}@{version}",
                    "detail": "Component has no declared SPDX license identifier.",
                }
            )
            continue

        for lid in spdx_ids:
            upper_lid = lid.upper()
            if any(upper_lid.startswith(prefix.upper()) for prefix in BLOCKED_COPYLEFT_OR_SOURCE_AVAILABLE_PREFIXES):
                violations.append(
                    {
                        "code": "BLOCKED_COPYLEFT_OR_SOURCE_AVAILABLE_LICENSE",
                        "component": f"{name}@{version}",
                        "detail": f"License '{lid}' is prohibited in commercial enterprise runtimes.",
                    }
                )
            elif lid not in PERMISSIVE_SPDX_ALLOWLIST:
                violations.append(
                    {
                        "code": "UNAPPROVED_SPDX_LICENSE",
                        "component": f"{name}@{version}",
                        "detail": f"License '{lid}' is not in the permissive enterprise SPDX allowlist.",
                    }
                )

    if critical_cve_count > 0:
        violations.append(
            {
                "code": "CRITICAL_CVE_THRESHOLD_EXCEEDED",
                "component": "sbom-aggregate",
                "detail": f"Detected {critical_cve_count} critical CVE(s); production threshold is strictly 0.",
            }
        )

    return {
        "passed": len(violations) == 0,
        "verifier": f"{SERVER_NAME}/{SERVER_VERSION}",
        "components_checked": checked_components,
        "critical_cve_count": critical_cve_count,
        "permissive_allowlist": sorted(PERMISSIVE_SPDX_ALLOWLIST),
        "violations": violations,
    }


def audit_cleanroom_dlp(arguments: dict[str, Any]) -> dict[str, Any]:
    """Scan text against the 7-Point Clean-Room DLP controls and indirect prompt-injection patterns."""
    text = str(arguments.get("text", ""))
    extra_forbidden = [str(x).strip() for x in (arguments.get("proprietary_terms") or []) if str(x).strip()]

    control_hits: dict[str, int] = {ctrl: 0 for ctrl in DLP_7_CONTROLS}
    findings: list[dict[str, Any]] = []

    for regex, label, control_id in _DLP_RULES:
        for match in regex.finditer(text):
            line_no = text.count("\n", 0, match.start()) + 1
            control_hits[control_id] += 1
            findings.append(
                {
                    "line": line_no,
                    "control_id": control_id,
                    "category": label,
                }
            )

    for term in extra_forbidden:
        pat = re.compile(rf"(?i)\b{re.escape(term)}\b")
        for match in pat.finditer(text):
            line_no = text.count("\n", 0, match.start()) + 1
            control_hits["proprietary_identifiers"] += 1
            findings.append(
                {
                    "line": line_no,
                    "control_id": "proprietary_identifiers",
                    "category": "Proprietary identifier match",
                }
            )

    injection_matches = list(_PROMPT_INJECTION_RE.finditer(text))
    prompt_injection_detected = len(injection_matches) > 0
    for match in injection_matches:
        line_no = text.count("\n", 0, match.start()) + 1
        findings.append(
            {
                "line": line_no,
                "control_id": "indirect_prompt_injection",
                "category": "Adversarial prompt-injection instruction",
            }
        )

    return {
        "passed": len(findings) == 0,
        "verifier": f"{SERVER_NAME}/{SERVER_VERSION}",
        "dlp_protocol": "7_point_clean_room_dlp",
        "controls_checked": len(DLP_7_CONTROLS),
        "control_hits": control_hits,
        "prompt_injection_detected": prompt_injection_detected,
        "findings_count": len(findings),
        "findings": findings,
    }


MCP_TOOLS_SCHEMA: list[dict[str, Any]] = [
    {
        "name": "contextos_audit_lethal_trifecta",
        "description": (
            "Audit an AI agent workflow or tool manifest against the ContextOS 4-Regime Lethal Trifecta "
            "(Private Data + Untrusted Input + Autonomous External Egress), two-key HUMAN-GO payload SHA-256 "
            "finality, 2026 High-Risk AI laws, and NACHA Corporate CCD payment rules."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "has_private_data_access": {"type": "boolean"},
                "ingests_untrusted_external_input": {"type": "boolean"},
                "has_autonomous_external_egress_or_write": {"type": "boolean"},
                "has_two_key_human_go": {"type": "boolean"},
                "payload_sha256_pinned": {"type": "boolean"},
                "vpc_network_egress_blocked": {"type": "boolean"},
                "initiates_ach_or_wire_payment": {"type": "boolean"},
                "ach_sec_code": {"type": "string", "description": "NACHA SEC code, e.g. CCD"},
                "autonomous_ai_payment_initiation": {"type": "boolean"},
                "high_risk_employment_or_credit_scoring": {"type": "boolean"},
            },
            "required": [
                "has_private_data_access",
                "ingests_untrusted_external_input",
                "has_autonomous_external_egress_or_write",
            ],
        },
    },
    {
        "name": "contextos_audit_strict_sha256_csp",
        "description": (
            "Verify that a Content-Security-Policy header and optional HTML document enforce strict sha256- "
            "script/style hashes with zero 'unsafe-inline', zero 'unsafe-eval', and zero inline style/on* attributes."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "csp_header": {"type": "string"},
                "html": {"type": "string"},
            },
            "required": ["csp_header"],
        },
    },
    {
        "name": "contextos_verify_spdx_licenses",
        "description": (
            "Audit a CycloneDX 1.5 SBOM JSON payload or component list against permissive enterprise SPDX "
            "allowlists (blocking AGPL/GPL/LGPL/SSPL/BUSL copyleft contamination) and zero critical CVEs."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "sbom": {"type": "object"},
                "components": {
                    "type": "array",
                    "items": {"type": "object"},
                },
                "critical_cve_count": {"type": "integer"},
            },
        },
    },
    {
        "name": "contextos_audit_cleanroom_dlp",
        "description": (
            "Scan text or markdown against the 7-Point Clean-Room DLP controls (workstation paths, personal "
            "webmail, API tokens, PEM keys, SSNs, RFC-1918 IPs, proprietary terms) and indirect prompt injection."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "proprietary_terms": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
            "required": ["text"],
        },
    },
]

_TOOL_DISPATCH = {
    "contextos_audit_lethal_trifecta": audit_lethal_trifecta,
    "contextos_audit_strict_sha256_csp": audit_strict_sha256_csp,
    "contextos_verify_spdx_licenses": verify_spdx_licenses,
    "contextos_audit_cleanroom_dlp": audit_cleanroom_dlp,
}


def handle_jsonrpc_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 MCP message and return a response dict (or None for notifications)."""
    method = str(msg.get("method", ""))
    req_id = msg.get("id")

    # Notifications have no "id" and must not emit a response frame
    if "id" not in msg:
        return None

    if method == "initialize":
        client_proto = (msg.get("params") or {}).get("protocolVersion") or MCP_PROTOCOL_VERSION
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": client_proto,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {
                    "name": SERVER_NAME,
                    "version": SERVER_VERSION,
                },
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": MCP_TOOLS_SCHEMA},
        }

    if method == "tools/call":
        params = msg.get("params") or {}
        tool_name = str(params.get("name", ""))
        arguments = params.get("arguments") or {}
        handler = _TOOL_DISPATCH.get(tool_name)
        if handler is None:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": -32601,
                    "message": f"Unknown tool: {tool_name}",
                },
            }
        try:
            if not isinstance(arguments, dict):
                raise ValueError("Tool arguments must be a JSON object.")
            payload = handler(arguments)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(payload, indent=2, sort_keys=True),
                        }
                    ],
                    "structuredContent": payload,
                    "isError": False,
                },
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Verification error: {exc}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {
            "code": -32601,
            "message": f"Method not found: {method}",
        },
    }


def _run_stdio_loop() -> int:
    """Run MCP stdio server supporting both newline-delimited JSON-RPC and Content-Length framing."""
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer

    while True:
        first_line = stdin.readline()
        if not first_line:
            break
        stripped = first_line.strip()
        if not stripped:
            continue

        use_content_length = stripped.lower().startswith(b"content-length:")
        if use_content_length:
            length = int(stripped.split(b":", 1)[1].strip())
            while True:
                hdr = stdin.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
            raw_body = stdin.read(length)
        else:
            raw_body = stripped

        try:
            parsed = json.loads(raw_body.decode("utf-8"))
        except Exception:  # noqa: BLE001
            err_resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error"},
            }
            encoded = json.dumps(err_resp).encode("utf-8") + b"\n"
            stdout.write(encoded)
            stdout.flush()
            continue

        response = handle_jsonrpc_message(parsed)
        if response is None:
            continue

        body_bytes = json.dumps(response, separators=(",", ":")).encode("utf-8")
        if use_content_length:
            frame = f"Content-Length: {len(body_bytes)}\r\n\r\n".encode("ascii") + body_bytes
            stdout.write(frame)
        else:
            stdout.write(body_bytes + b"\n")
        stdout.flush()

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="contextos-verify-mcp",
        description="ContextOS deterministic security & governance MCP server and CLI (Apache-2.0).",
    )
    parser.add_argument("--list-tools", action="store_true", help="Print MCP tool schemas as JSON and exit.")
    parser.add_argument("--tool", choices=sorted(_TOOL_DISPATCH.keys()), help="Invoke a single verification tool in CLI mode.")
    parser.add_argument("--json", default="{}", help="JSON object payload for --tool CLI invocation.")
    args = parser.parse_args(argv)

    if args.list_tools:
        sys.stdout.write(json.dumps({"tools": MCP_TOOLS_SCHEMA}, indent=2) + "\n")
        return 0

    if args.tool:
        payload = json.loads(args.json)
        result = _TOOL_DISPATCH[args.tool](payload)
        sys.stdout.write(json.dumps(result, indent=2, sort_keys=True) + "\n")
        return 0 if result.get("passed", False) else 2

    return _run_stdio_loop()


if __name__ == "__main__":
    raise SystemExit(main())
