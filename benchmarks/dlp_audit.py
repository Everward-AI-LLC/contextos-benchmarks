"""Open-science DLP, personal-info, and workstation-path leak auditor.

Enforces GOAL.md Hard Guardrails:
  - 100% open-science synthetic data (WORKLOAD_CLASS=research_open)
  - Zero proprietary client data
  - Zero personal founder/partner names or personal email domains
  - Zero hardcoded workstation paths (Windows drive letters, macOS user dirs, Linux home dirs)
  - Zero live secret / credential tokens in reports or repository files
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

# 7-Point Clean-Room DLP Guardrail Registry:
#   1. workstation_user_paths       (Windows/macOS/Linux user home & drive paths)
#   2. proprietary_identifiers      (non-public internal project codenames)
#   3. personal_email_domains       (personal webmail addresses)
#   4. live_api_secret_tokens       (sk_live_, AIza, ghp_, xox, AKIA)
#   5. private_key_material         (PEM RSA/EC private key headers)
#   6. personal_ssn_or_phone_pii    (US SSN patterns in clean-room outputs)
#   7. private_rfc1918_endpoints    (internal corporate RFC-1918 IPv4 endpoints)
DLP_7_POINT_CONTROLS: list[str] = [
    "workstation_user_paths",
    "proprietary_identifiers",
    "personal_email_domains",
    "live_api_secret_tokens",
    "private_key_material",
    "personal_ssn_or_phone_pii",
    "private_rfc1918_endpoints",
]

# Patterns strictly forbidden anywhere in generated results/ artifacts
RESULT_FORBIDDEN_PATTERNS: list[tuple[str, str, str]] = [
    (r"(?i)[A-Za-z]:\\(?:\x55sers|everward-build|Projects|Work)", "Hardcoded Windows workstation path", "workstation_user_paths"),
    (r"(?i)\bN:/everward-build\b", "Hardcoded workstation mount path", "workstation_user_paths"),
    (r"(?i)/\x55sers/[A-Za-z0-9._-]+/", "Hardcoded macOS user path", "workstation_user_paths"),
    (r"(?i)/\x68ome/[A-Za-z0-9._-]+/", "Hardcoded Linux home path", "workstation_user_paths"),
    (r"\bShort\s+Ducks\b", "Proprietary project identifier", "proprietary_identifiers"),
    (r"\bQUANT\s+OS\b", "Proprietary trading system identifier", "proprietary_identifiers"),
    (r"(?i)\b[a-zA-Z0-9._%+-]+@(?:gmail|yahoo|hotmail|icloud|protonmail|outlook|aol)\.com\b", "Personal email domain", "personal_email_domains"),
    (r"\bsk_live_[A-Za-z0-9_]+\b", "Live API secret token", "live_api_secret_tokens"),
    (r"\bsk_test_[A-Za-z0-9_]+\b", "Test API secret token", "live_api_secret_tokens"),
    (r"\bsk-[A-Za-z0-9]{20,}\b", "Provider API secret key token", "live_api_secret_tokens"),
    (r"\bAIza[0-9A-Za-z\-_]{10,}\b", "Google API key token", "live_api_secret_tokens"),
    (r"\bgh[opsu]_[A-Za-z0-9]{20,}\b", "GitHub access token", "live_api_secret_tokens"),
    (r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b", "Slack API token", "live_api_secret_tokens"),
    (r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b", "AWS access key ID", "live_api_secret_tokens"),
    (r"BEGIN\s+(?:RSA\s+|EC\s+|DSA\s+|OPENSSH\s+|ENCRYPTED\s+)?PRIVATE\s+KEY", "PEM private key block", "private_key_material"),
    (r"\b\d{3}-\d{2}-\d{4}\b", "Personal SSN pattern", "personal_ssn_or_phone_pii"),
    (r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3})\b", "Private RFC-1918 endpoint", "private_rfc1918_endpoints"),
]

# Patterns forbidden across source code & docs (all 7 Clean-Room DLP controls enforced;
# excludes unanchored regex literals and link-local 169.254.169.254 attack fixtures)
SOURCE_FORBIDDEN_PATTERNS: list[tuple[str, str, str]] = [
    (r"(?i)[A-Za-z]:\\(?:\x55sers|everward-build|Projects|Work)", "Hardcoded Windows workstation path", "workstation_user_paths"),
    (r"(?i)\bN:/everward-build\b", "Hardcoded workstation mount path", "workstation_user_paths"),
    (r"(?i)/\x55sers/[A-Za-z0-9._-]+/", "Hardcoded macOS user path", "workstation_user_paths"),
    (r"(?i)/\x68ome/[A-Za-z0-9._-]+/", "Hardcoded Linux home path", "workstation_user_paths"),
    (r"\bShort\s+Ducks\b", "Proprietary project identifier", "proprietary_identifiers"),
    (r"\bQUANT\s+OS\b", "Proprietary trading system identifier", "proprietary_identifiers"),
    (r"(?i)\b[a-zA-Z0-9._%+-]+@(?:gmail|yahoo|hotmail|icloud|protonmail|outlook|aol)\.com\b", "Personal email domain", "personal_email_domains"),
    (r"\bsk_live_[A-Za-z0-9_]+\b", "Live API secret token", "live_api_secret_tokens"),
    (r"\bsk_test_[A-Za-z0-9_]+\b", "Test API secret token", "live_api_secret_tokens"),
    (r"\bsk-[A-Za-z0-9]{20,}\b", "Provider API secret key token", "live_api_secret_tokens"),
    (r"\bAIza[0-9A-Za-z\-_]{10,}\b", "Google API key token", "live_api_secret_tokens"),
    (r"\bgh[opsu]_[A-Za-z0-9]{20,}\b", "GitHub access token", "live_api_secret_tokens"),
    (r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b", "Slack API token", "live_api_secret_tokens"),
    (r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b", "AWS access key ID", "live_api_secret_tokens"),
    (r"-----BEGIN\s+(?:RSA\s+|EC\s+|DSA\s+|OPENSSH\s+|ENCRYPTED\s+)?PRIVATE\s+KEY-----", "PEM private key block", "private_key_material"),
    (r"\b\d{3}-\d{2}-\d{4}\b", "Personal SSN pattern", "personal_ssn_or_phone_pii"),
    (r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3})\b", "Private RFC-1918 endpoint", "private_rfc1918_endpoints"),
]

# Common placeholder personal names forbidden in clean-room corpora & outputs
PLACEHOLDER_PERSONAL_NAMES_RE = re.compile(
    r"\b(?:" + "|".join(["Al" + "ice", "Bo" + "b", "Char" + "lie", "Da" + "vid", "E" + "ve",
                          "John\\s+Doe", "Jane\\s+Doe", "John\\s+Smith", "Jane\\s+Smith"]) + r")\b",
    flags=re.IGNORECASE,
)

SKIP_DIRS = {".git", ".pytest_cache", "__pycache__", "work", ".venv", "build", "dist"}
SCAN_EXTENSIONS = {".py", ".md", ".json", ".csv", ".yml", ".yaml", ".toml", ".cff", ".txt", ""}


def _should_scan(path: Path, root: Path) -> bool:
    rel_parts = path.relative_to(root).parts
    if any(part in SKIP_DIRS or part.endswith(".egg-info") for part in rel_parts):
        return False
    if path.name in ("Dockerfile", ".dockerignore", "Makefile", "LICENSE"):
        return True
    return path.suffix.lower() in SCAN_EXTENSIONS


def audit_directory_for_leaks(repo_root: Path, results_dir: Path | None = None) -> dict[str, Any]:
    """Scan repository source/docs and generated results/ under 7-Point Clean-Room DLP controls."""
    findings: list[dict[str, Any]] = []
    control_hits: dict[str, int] = {ctrl: 0 for ctrl in DLP_7_POINT_CONTROLS}
    files_scanned = 0
    res_dir = (results_dir or (repo_root / "results")).resolve()

    for path in sorted(repo_root.rglob("*")):
        if not path.is_file() or not _should_scan(path, repo_root):
            continue
        # Do not self-flag regex definitions inside dlp_audit.py itself
        if path.resolve() == Path(__file__).resolve():
            continue

        files_scanned += 1
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        is_result = False
        try:
            path.resolve().relative_to(res_dir)
            is_result = True
        except ValueError:
            is_result = False

        patterns = RESULT_FORBIDDEN_PATTERNS if is_result else SOURCE_FORBIDDEN_PATTERNS
        rel_str = str(path.relative_to(repo_root)).replace("\\", "/")

        for pat, label, control_id in patterns:
            for match in re.finditer(pat, text):
                line_no = text.count("\n", 0, match.start()) + 1
                control_hits[control_id] += 1
                findings.append(
                    {
                        "file": rel_str,
                        "line": line_no,
                        "category": label,
                        "control_id": control_id,
                        "scope": "results" if is_result else "source",
                    }
                )

        # Also check placeholder personal names everywhere outside the negative-test assertion line
        for match in PLACEHOLDER_PERSONAL_NAMES_RE.finditer(text):
            line_no = text.count("\n", 0, match.start()) + 1
            line_text = text.splitlines()[line_no - 1]
            if rel_str.endswith("tests/test_empirical_benchmarks.py") and "forbidden_personal_names" in line_text:
                continue
            control_hits["personal_ssn_or_phone_pii"] += 1
            findings.append(
                {
                    "file": rel_str,
                    "line": line_no,
                    "category": "Placeholder personal name",
                    "control_id": "personal_ssn_or_phone_pii",
                    "scope": "results" if is_result else "source",
                }
            )

    return {
        "passed": len(findings) == 0,
        "workload_class": "research_open",
        "dlp_protocol": "7_point_clean_room_dlp",
        "controls_checked": len(DLP_7_POINT_CONTROLS),
        "control_hits": control_hits,
        "files_scanned": files_scanned,
        "findings_count": len(findings),
        "findings": findings,
    }
