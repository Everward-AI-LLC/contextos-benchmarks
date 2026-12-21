"""Open-science DLP, personal-info, and workstation-path leak auditor.

Enforces GOAL.md Hard Guardrails:
  - 100% open-science synthetic data (WORKLOAD_CLASS=research_open)
  - Zero proprietary client data
  - Zero personal founder/partner names or personal email domains
  - Zero hardcoded workstation paths (Windows drive letters, /Users/, /home/<user>)
  - Zero live secret / credential tokens in reports or repository files
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

# Patterns strictly forbidden anywhere in generated results/ artifacts
RESULT_FORBIDDEN_PATTERNS: list[tuple[str, str]] = [
    (r"[A-Za-z]:\\(?:Users|everward-build|Projects|Work)", "Hardcoded Windows workstation path"),
    (r"\bN:/everward-build\b", "Hardcoded workstation mount path"),
    (r"/Users/[A-Za-z0-9._-]+/", "Hardcoded macOS user path"),
    (r"/home/[A-Za-z0-9._-]+/", "Hardcoded Linux home path"),
    (r"\bShort\s+Ducks\b", "Proprietary project identifier"),
    (r"\bQUANT\s+OS\b", "Proprietary trading system identifier"),
    (r"\bsk_live_[A-Za-z0-9_]+\b", "Live API secret token"),
    (r"\bAIza[0-9A-Za-z\-_]{10,}\b", "Google API key token"),
    (r"BEGIN\s+(?:RSA\s+|EC\s+)?PRIVATE\s+KEY", "PEM private key block"),
    (r"\bghp_[A-Za-z0-9]{20,}\b", "GitHub personal access token"),
    (r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b", "Slack API token"),
    (r"\bAKIA[0-9A-Z]{16}\b", "AWS access key ID"),
    (r"\b[a-zA-Z0-9._%+-]+@(?:gmail|yahoo|hotmail|icloud|protonmail)\.com\b", "Personal email domain"),
]

# Patterns forbidden across source code & docs (excludes synthetic attack fixture strings in exp4)
SOURCE_FORBIDDEN_PATTERNS: list[tuple[str, str]] = [
    (r"[A-Za-z]:\\(?:Users|everward-build|Projects|Work)", "Hardcoded Windows workstation path"),
    (r"\bN:/everward-build\b", "Hardcoded workstation mount path"),
    (r"/Users/[A-Za-z0-9._-]+/", "Hardcoded macOS user path"),
    (r"/home/[A-Za-z0-9._-]+/", "Hardcoded Linux home path"),
    (r"\bShort\s+Ducks\b", "Proprietary project identifier"),
    (r"\bQUANT\s+OS\b", "Proprietary trading system identifier"),
    (r"\bghp_[A-Za-z0-9]{20,}\b", "GitHub personal access token"),
    (r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b", "Slack API token"),
    (r"\bAKIA[0-9A-Z]{16}\b", "AWS access key ID"),
    (r"\b[a-zA-Z0-9._%+-]+@(?:gmail|yahoo|hotmail|icloud|protonmail)\.com\b", "Personal email domain"),
]

SKIP_DIRS = {".git", ".pytest_cache", "__pycache__", "work", ".venv", "build", "dist"}
SCAN_EXTENSIONS = {".py", ".md", ".json", ".csv", ".yml", ".yaml", ".toml", ".cff", ".txt", ""}


def _should_scan(path: Path, root: Path) -> bool:
    rel_parts = path.relative_to(root).parts
    if any(part in SKIP_DIRS or part.endswith(".egg-info") for part in rel_parts):
        return False
    if path.name in ("Dockerfile", "Makefile", "LICENSE"):
        return True
    return path.suffix.lower() in SCAN_EXTENSIONS


def audit_directory_for_leaks(repo_root: Path, results_dir: Path | None = None) -> dict[str, Any]:
    """Scan repository source/docs and generated results/ for any DLP or guardrail leaks."""
    findings: list[dict[str, Any]] = []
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

        for pat, label in patterns:
            for match in re.finditer(pat, text):
                line_no = text.count("\n", 0, match.start()) + 1
                findings.append(
                    {
                        "file": rel_str,
                        "line": line_no,
                        "category": label,
                        "scope": "results" if is_result else "source",
                    }
                )

    return {
        "passed": len(findings) == 0,
        "workload_class": "research_open",
        "files_scanned": files_scanned,
        "findings_count": len(findings),
        "findings": findings,
    }
