"""End-to-End Multi-Tier Runner & Report Compiler for Everward Independent Commercial Readiness (Lanes 1-5).

Executes black-box acceptance probes across isolated read-only checkouts of:
  1. origin/main baseline
  2. Codex feat/autonomous-operations-revenue-readiness candidate branches
  3. Codex remediated candidate PR stack (codex/ev28-operations, feat/founder-daily-operations,
     codex/ev28-cloud-vpc, feat/dr15-glean-pitch-and-caught-leaks-roi)

Verifies read-only checkout immutability before and after execution, enforces 7-Point
Clean-Room DLP compliance (0 workstation paths, 0 personal names, 0 identifiable prospects),
and emits structured JSON + Markdown reports into reports/everward-commercial-readiness/.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any
from zipfile import ZipFile

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from benchmarks.dlp_audit import audit_directory_for_leaks  # noqa: E402


def _load_sibling(module_filename: str):
    path = Path(__file__).resolve().parent / module_filename
    spec = importlib.util.spec_from_file_location(f"everward_cr_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {module_filename}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _git_ref_oid(checkout_dir: Path | None, ref: str = "HEAD") -> str | None:
    if checkout_dir is None or not (checkout_dir / ".git").exists():
        return None
    proc = subprocess.run(
        ["git", "-C", str(checkout_dir), "rev-parse", ref],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.stdout.strip() if proc.returncode == 0 else None


def passed_scenarios(report: dict[str, Any]) -> bool:
    """Require every independent case, even if aggregate counts appear green."""
    rows = report.get("scenarios", [])
    return (
        report.get("mode") == "live_blackbox_execution"
        and report.get("scenarios_total") == report.get("scenarios_passed") == len(rows) == 24
        and report.get("scenarios_failed") == 0
        and {row["scenario_id"] for row in rows} == {f"SCN-{n:02d}" for n in range(1, 25)}
        and all(row.get("verdict") == "PASS" for row in rows)
    )


def candidate_receipt(oids, scenarios, register):
    """Record offline results separately from outstanding commercial obligations."""
    projects = ("contextos", "contextos-vpc-iac", "smb-modernization-funnel", "everward-site")
    heads = {repo: oids.get(repo + "_remediated_candidate", "") for repo in projects}
    if (oids != register.get("tested_commit_oids")
            or not all(isinstance(h, str) and re.fullmatch("[0-9a-f]{40}", h) for h in heads.values())):
        raise ValueError("Expected four complete candidate revisions matching the register.")
    rows = register["defects"]
    if (len(rows) != 24 or {r["defect_id"] for r in rows} != {f"EVW-DEF-{n:03d}" for n in range(1, 25)}
            or any(r.get("severity") not in {"P0", "P1", "P2"} for r in rows)):
        raise ValueError("The defect register is incomplete or has changed scope.")
    holds = sorted(
        row["defect_id"] for row in rows if row["severity"] == "P0"
        and row["status_on_codex_candidate"].split(maxsplit=1)[0] != "REMEDIATED_IN_UNMERGED_PR"
    )
    encoded = json.dumps([heads, scenarios, register], sort_keys=True, separators=(",", ":")).encode()
    return {
        "candidate_heads": heads,
        "all_scenarios_passed": passed_scenarios(scenarios),
        "commercial_p0_holds": holds,
        "release_authorized": False,
        "evidence_sha256": hashlib.sha256(encoded).hexdigest(),
    }


def _render_markdown_report(
    verdict: dict[str, Any],
    lane1: dict[str, Any],
    lane2: dict[str, Any],
    lane3: dict[str, Any],
    lane4: dict[str, Any],
    lane5: dict[str, Any],
) -> str:
    oids = verdict["tested_commit_oids"]
    receipt = verdict.get("candidate_receipt")
    l1_main = lane1.get("origin_main_probe")
    l1_auton = lane1.get("codex_autonomous_ops_probe")
    l1_rem = lane1.get("codex_remediated_candidate_probe")
    l2_main = lane2.get("origin_main")
    l2_auton = lane2.get("codex_autonomous_ops_candidate")
    l2_rem = lane2.get("codex_remediated_candidate") or {}
    counts = lane5["remediated_candidate_disposition_counts"]

    def tested(key: str) -> str:
        return oids.get(key, "Not run")

    def result(report: dict | None) -> str:
        if not report:
            return "Not run"
        if report.get("mode") != "live_blackbox_execution":
            return "No black-box run"
        if passed_scenarios(report):
            return "PASS (24/24)"
        return "HOLD (incomplete or failed evidence)"

    def measure(probe, section, fields):
        if not probe:
            return "Not run"
        data = probe.get(section) or {}
        values = []
        for key in fields:
            value = data.get(key)
            if key == "reported_counts":
                value = (value or {}).get("working")
            if key == "unreachable_pods" and isinstance(value, list):
                value = len(value)
            values.append(str(value) if value is not None else "Unknown")
        return " / ".join(values)

    lines = [
        "# Independent commercial readiness assessment",
        "",
        f"**{verdict['release_recommendation']}**",
        "",
        "This offline run grants no release, payment, filing or outreach authority.",
        "The historical register preserves prior findings until independent evidence closes them.",
        "",
        "## Tested revisions",
        "",
        "| Checkout | Commit |",
        "|---|---|",
    ]
    for key, oid in sorted(oids.items()):
        lines.append(f"| `{key}` | `{oid}` |")

    lines.extend(["", "## Current evidence", ""])
    if receipt:
        # Do not display a passing receipt beside a different run's rows.
        if receipt != candidate_receipt(oids, l2_rem, lane5):
            raise ValueError("The candidate receipt does not match this run.")
        held = ", ".join(receipt["commercial_p0_holds"]) or "No listed P0 holds"
        lines.extend([
            f"Candidate evidence SHA-256 `{receipt['evidence_sha256']}`",
            "",
            f"**Commercial decision remains on hold.** {held}.",
        ])
    else:
        lines.append("No complete four-repository receipt. Keep the release on hold.")

    raw = lane3.get("population_counts", {}).get("qualified_top_100", "Unknown")
    clean = lane3.get("personalization_and_copy_audit", {}).get("clean_defect_free_bundles_without_remediation", "Unknown")
    roi = (lane4.get("codex_remediated_candidate") or {}).get("cfo_roi_and_value_justification", {})
    lines.extend([
        "",
        f"- Contractor candidate checks — {result(l2_rem if receipt else None)}",
        f"- Raw acquisition pack — {clean} clean drafts among {raw} sampled. Delivery remains disabled.",
        f"- Commercial model — {roi.get('funnel_calculator_ts_multiplier', 'Unknown')} calculator multiplier, "
        f"{roi.get('real_external_customer_case_studies_count', 'Unknown')} external case studies. Live payments require separate proof.",
        f"- Historical defect counts — {counts['REMEDIATED_IN_UNMERGED_PR']} proposed repairs, "
        f"{counts['PARTIAL']} partial and {counts['OPEN']} open.",
        "",
        "## Operations probes",
        "",
        "| Measure | Main | Autonomous operations | Candidate |",
        "|---|---|---|---|",
    ])
    runtime_keys = ("contextos_origin_main", "contextos_autonomous_ops_candidate", "contextos_remediated_candidate")
    lines.append("| Runtime revision | " + " | ".join(tested(key) for key in runtime_keys) + " |")
    probes = [probe if oids.get(key) else None for probe, key in zip((l1_main, l1_auton, l1_rem), runtime_keys)]
    for label, section, *fields in (
        ("Reported working workflows", "customer_zero_audit", "reported_counts"),
        ("Claimed monthly savings in USD", "customer_zero_audit", "reported_monthly_saas_avoided_usd"),
        ("Expired leases recovered", "pods_and_operations", "expired_lease_recovery_verified"),
        ("Unreachable pods", "pods_and_operations", "unreachable_pods"),
        ("Recurring billing invoked", "pods_and_operations", "recurring_billing_invoked_by_daemon"),
        ("Cold-start monthly close", "pods_and_operations", "cold_start_monthly_close_healthy"),
        ("Model skill execution", "pods_and_operations", "llm_skill_execution_in_daemon"),
        ("Non-director unlocks locked RFC", "permissions_and_rbac", "non_director_can_unlock_locked_rfc"),
        ("Non-director deletes work / posts to ledger", "permissions_and_rbac",
         "non_director_can_delete_work_item", "non_director_can_post_gl_journal"),
        ("Superseded quote remains pending", "ceremony_and_invalidation", "superseded_quote_still_pending_in_ceremony"),
        ("Receipt deletion blocked / journal changes blocked", "evidence_and_reconciliation",
         "prov_receipt_deletion_blocked", "gl_journal_mutation_blocked"),
        ("Tax reserve account 1050", "evidence_and_reconciliation", "chart_of_accounts_has_1050_tax_reserve"),
    ):
        lines.append(f"| {label} | " + " | ".join(measure(p, section, fields) for p in probes) + " |")

    lines.extend(["", "## Contractor scenarios", "",
                  "| Scenario | Category | Main | Autonomous operations | Candidate | Linked defects |",
                  "|---|---|---|---|---|---|"])

    def scenario_map(report, key):
        if not report or not oids.get(key) or report.get("mode") != "live_blackbox_execution":
            return {}
        return {s["scenario_id"]: s["verdict"] for s in report.get("scenarios", [])}

    results = [scenario_map(report, key) for report, key in zip((l2_main, l2_auton, l2_rem), runtime_keys)]
    for scenario in l2_rem.get("scenarios", []):
        sid = scenario["scenario_id"]
        linked = ", ".join(scenario.get("defect_refs", [])) or "—"
        values = " | ".join(column.get(sid, "Not run") for column in results)
        lines.append(f"| {sid} | {scenario['category']} | {values} | {linked} |")

    lines.extend([
        "", "## Historical defect register", "",
        "The following statuses come from the reference assessment. The current run does not retest every release criterion.",
        "",
        "| ID | Severity | Lane | Owner | Main | Autonomous operations | Original candidate |",
        "|---|---|---|---|---|---|---|",
    ])
    for defect in lane5["defects"]:
        labels = [defect[k].split(" (")[0] for k in (
            "status_on_origin_main", "status_on_codex_autonomous_ops", "status_on_codex_candidate")]
        lines.append(f"| {defect['defect_id']} | {defect['severity']} | {defect['lane']} | "
                     f"{defect['owner_role']} | " + " | ".join(labels) + " |")
    lines.extend(["", "The companion `lane5_defect_register.json` lists reproduction steps and acceptance criteria.", ""])
    return "\n".join(lines)


def run_suite(
    *,
    out_dir: Path,
    contextos_main: Path | None,
    contextos_auton: Path | None,
    contextos_remediated: Path | None,
    contextos_daily: Path | None = None,
    funnel_main: Path | None = None,
    funnel_auton: Path | None = None,
    funnel_remediated: Path | None = None,
    vpc_main: Path | None = None,
    vpc_remediated: Path | None = None,
    site_main: Path | None = None,
    site_remediated: Path | None = None,
    vault_root: Path | None = None,
    hr_root: Path | None = None,
    legal_root: Path | None = None,
    prospect_pack_dir: Path | None = None,
) -> dict[str, Any]:
    l1_mod = _load_sibling("lane1_acceptance.py")
    l2_mod = _load_sibling("contractor_scenarios.py")
    l345_mod = _load_sibling("lane3_4_5_evaluators.py")

    tested_oids: dict[str, str] = {
        "contextos-benchmarks_base_main": _git_ref_oid(REPO_ROOT, "origin/main") or _git_ref_oid(REPO_ROOT) or "unknown",
    }
    tracked_dirs: dict[str, Path] = {}
    for key, p in [
        ("contextos_origin_main", contextos_main),
        ("contextos_autonomous_ops_candidate", contextos_auton),
        ("contextos_founder_daily_ops_candidate", contextos_daily),
        ("contextos_remediated_candidate", contextos_remediated),
        ("smb-modernization-funnel_origin_main", funnel_main),
        ("smb-modernization-funnel_autonomous_ops_candidate", funnel_auton),
        ("smb-modernization-funnel_remediated_candidate", funnel_remediated),
        ("contextos-vpc-iac_origin_main", vpc_main),
        ("contextos-vpc-iac_remediated_candidate", vpc_remediated),
        ("everward-site_origin_main", site_main),
        ("everward-site_remediated_candidate", site_remediated),
        ("everward-vault_origin_main", vault_root),
        ("everward-vault-hr_origin_main", hr_root),
        ("everward-vault-legal_origin_main", legal_root),
    ]:
        oid = _git_ref_oid(p)
        if oid and p is not None:
            tested_oids[key] = oid
            tracked_dirs[key] = p

    def _assert_readonly_checkouts_clean() -> None:
        for key, directory in tracked_dirs.items():
            changed = subprocess.check_output(
                ["git", "-C", str(directory), "status", "--porcelain", "--untracked-files=all"],
                text=True,
            )
            if changed or _git_ref_oid(directory) != tested_oids[key]:
                raise RuntimeError(f"Read-only checkout dirtied or drifted: {key}")

    _assert_readonly_checkouts_clean()

    primary_ctx_cand = contextos_remediated or contextos_auton
    primary_funnel_cand = funnel_remediated or funnel_auton
    primary_vpc_cand = vpc_remediated or vpc_main
    primary_site_cand = site_remediated or site_main

    with tempfile.TemporaryDirectory(prefix="carbon-readiness-vault-") as tmp:
        scratch = Path(tmp)
        ref_vault: Path | None = None
        if vault_root and "everward-vault_origin_main" in tested_oids:
            snap_zip = scratch / "vault.zip"
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(vault_root),
                    "archive",
                    "--format=zip",
                    "--output",
                    str(snap_zip),
                    tested_oids["everward-vault_origin_main"],
                ],
                check=True,
            )
            ref_vault = scratch / "vault"
            with ZipFile(snap_zip) as zf:
                zf.extractall(ref_vault)
        ref_hr = scratch / "synthetic-hr"
        ref_legal = scratch / "synthetic-legal"
        ref_hr.mkdir(parents=True, exist_ok=True)
        ref_legal.mkdir(parents=True, exist_ok=True)

        # Lane 1 across all 3 tiers
        main_l1 = None
        auton_l1 = None
        rem_l1 = None
        if contextos_main and ref_vault:
            main_l1 = l1_mod.probe_contextos_checkout(
                label="origin_main",
                commit_oid=tested_oids["contextos_origin_main"],
                contextos_root=contextos_main,
                vault_root=ref_vault,
                hr_root=ref_hr,
                legal_root=ref_legal,
            )
        if contextos_auton and ref_vault:
            auton_l1 = l1_mod.probe_contextos_checkout(
                label="codex_autonomous_ops_candidate",
                commit_oid=tested_oids["contextos_autonomous_ops_candidate"],
                contextos_root=contextos_auton,
                vault_root=ref_vault,
                hr_root=ref_hr,
                legal_root=ref_legal,
            )
        if contextos_remediated and ref_vault:
            rem_l1 = l1_mod.probe_contextos_checkout(
                label="codex_remediated_candidate",
                commit_oid=tested_oids["contextos_remediated_candidate"],
                contextos_root=contextos_remediated,
                vault_root=ref_vault,
                hr_root=ref_hr,
                legal_root=ref_legal,
            )
        lane1_report = l1_mod.compile_lane1_report(
            main_probe=main_l1,
            auton_ops_probe=auton_l1,
            remediated_candidate_probe=rem_l1,
        )

        # Lane 2 across all 3 tiers
        l2_main = l2_mod.evaluate_contractor_scenarios(
            contextos_root=contextos_main,
            vpc_iac_root=vpc_main,
            funnel_root=funnel_main,
            vault_root=ref_vault,
        )
        l2_auton = None
        if contextos_auton:
            l2_auton = l2_mod.evaluate_contractor_scenarios(
                contextos_root=contextos_auton,
                vpc_iac_root=vpc_main,
                funnel_root=funnel_auton or funnel_main,
                vault_root=ref_vault,
            )
        l2_rem = l2_mod.evaluate_contractor_scenarios(
            contextos_root=primary_ctx_cand or contextos_main,
            vpc_iac_root=primary_vpc_cand,
            funnel_root=primary_funnel_cand or funnel_main,
            vault_root=ref_vault,
        )
        lane2_report = {
            "schema_version": "everward-lane2-contractor-scenarios/v1",
            "scenarios_count": len(l2_mod.SCENARIO_SPECS),
            "origin_main": l2_main,
            "codex_autonomous_ops_candidate": l2_auton,
            "codex_remediated_candidate": l2_rem,
            "codex_candidate": l2_rem,
        }

        # Lane 3 sanitized 100-prospect cohort audit
        lane3_report = l345_mod.evaluate_lane3_sanitized_cohort(prospect_pack_dir)

        # Lane 4 across all 3 tiers
        l4_main = None
        l4_auton = None
        l4_rem = None
        if contextos_main and ref_vault:
            l4_main = l345_mod.probe_lane4_commercial_and_roi(
                label="origin_main",
                commit_oid=tested_oids["contextos_origin_main"],
                contextos_root=contextos_main,
                vault_root=ref_vault,
                hr_root=ref_hr,
                legal_root=ref_legal,
                funnel_root=funnel_main,
                site_root=site_main,
            )
        if contextos_auton and ref_vault:
            l4_auton = l345_mod.probe_lane4_commercial_and_roi(
                label="codex_autonomous_ops_candidate",
                commit_oid=tested_oids["contextos_autonomous_ops_candidate"],
                contextos_root=contextos_auton,
                vault_root=ref_vault,
                hr_root=ref_hr,
                legal_root=ref_legal,
                funnel_root=funnel_auton or funnel_main,
                site_root=site_main,
            )
        if primary_ctx_cand and ref_vault:
            cand_oid = (
                tested_oids.get("contextos_remediated_candidate")
                or tested_oids.get("contextos_autonomous_ops_candidate")
                or "unknown"
            )
            l4_rem = l345_mod.probe_lane4_commercial_and_roi(
                label="codex_remediated_candidate",
                commit_oid=cand_oid,
                contextos_root=primary_ctx_cand,
                vault_root=ref_vault,
                hr_root=ref_hr,
                legal_root=ref_legal,
                funnel_root=primary_funnel_cand or funnel_main,
                site_root=primary_site_cand,
            )
        lane4_report = {
            "schema_version": "everward-lane4-commercial-roi-bundle/v1",
            "origin_main": l4_main,
            "codex_autonomous_ops_candidate": l4_auton,
            "codex_remediated_candidate": l4_rem,
            "codex_candidate": l4_rem,
        }

    # Lane 5
    lane5_report = l345_mod.build_lane5_readiness_and_defect_register(
        contextos_main_root=contextos_main,
        contextos_cand_root=primary_ctx_cand,
        vpc_iac_root=primary_vpc_cand,
        site_root=primary_site_cand,
        tested_oids=tested_oids,
    )

    lane5_report["assessment_scope"] = {
        "dispositions": "Historical register. A fresh offline scenario run cannot close commercial holds.",
        "tested_commit_oids": "Checkout inputs for this run. Prior case descriptions retain their original revisions.",
    }
    disp = lane5_report["remediated_candidate_disposition_counts"]
    unresolved_count = disp["PARTIAL"] + disp["OPEN"]
    verdict = {
        "schema_version": "everward-commercial-readiness/v1",
        "workload_class": "research_open",
        "release_recommendation": (
            "NO-GO_FOR_EXTERNAL_REVENUE_AND_UNATTENDED_AUTONOMY"
            if unresolved_count > 0
            else "CONDITIONAL_GO"
        ),
        "conditional_preformation_rehearsal_status": (
            "CONDITIONAL_GO_CLEAN_ROOM_REHEARSAL_AND_M1_FORMATION_KICKOFF_PENDING_PR_RATIFICATION_AND_HUMAN_GO"
        ),
        "tested_commit_oids": tested_oids,
        "headline_metrics": {
            "customer_zero_independent_counts": lane1_report["independent_classification_counts"],
            "contractor_scenarios_passed_on_origin_main": l2_main.get("scenarios_passed"),
            "contractor_scenarios_passed_on_autonomous_ops_branch": (l2_auton or {}).get("scenarios_passed"),
            "contractor_scenarios_passed_on_remediated_candidate": l2_rem.get("scenarios_passed"),
            "contractor_scenarios_total": l2_rem.get("scenarios_total"),
            "prospect_cohort_qualified_evaluated": lane3_report.get("population_counts", {}).get("qualified_top_100", 0),
            "prospect_cohort_clean_without_remediation": lane3_report.get("personalization_and_copy_audit", {}).get(
                "clean_defect_free_bundles_without_remediation", 0
            ),
            "defect_counts_by_severity": lane5_report["defect_counts_by_severity"],
            "remediated_candidate_disposition_counts": disp,
        },
        "unresolved_launch_risks": [
            "Recheck every head after independent PR review and integration.",
            "EVW-DEF-005 requires live provider and fee evidence under M6 approval.",
            "EVW-DEF-002 and EVW-DEF-006 require independent runtime, storage and release evidence.",
            "EVW-DEF-017 requires deployed timer and skill execution evidence.",
            "EVW-DEF-019 and EVW-DEF-020 need current cohort and customer outcome evidence.",
            "EVW-DEF-022 and SBG-15 need independent formation review.",
        ],
    }

    if all((contextos_remediated, vpc_remediated, funnel_remediated, site_remediated)):
        receipt = candidate_receipt(tested_oids, l2_rem, lane5_report)
        verdict["candidate_receipt"] = receipt
        if not receipt["all_scenarios_passed"] or receipt["commercial_p0_holds"]:
            verdict["release_recommendation"] = "NO-GO_FOR_EXTERNAL_REVENUE_AND_UNATTENDED_AUTONOMY"

    _assert_readonly_checkouts_clean()
    out_dir.mkdir(parents=True, exist_ok=True)
    files_to_write = {
        "commercial_readiness_verdict.json": verdict,
        "lane1_customer_zero_and_pods.json": lane1_report,
        "lane2_contractor_scenarios.json": lane2_report,
        "lane3_sanitized_cohort_audit.json": lane3_report,
        "lane4_commercial_and_roi_audit.json": lane4_report,
        "lane5_defect_register.json": lane5_report,
    }
    for fname, payload in files_to_write.items():
        (out_dir / fname).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    md_text = _render_markdown_report(verdict, lane1_report, lane2_report, lane3_report, lane4_report, lane5_report)
    (out_dir / "INDEPENDENT_RELEASE_READINESS_REPORT.md").write_text(md_text, encoding="utf-8")

    dlp_repo = audit_directory_for_leaks(REPO_ROOT)
    dlp_reports = audit_directory_for_leaks(REPO_ROOT, results_dir=out_dir)
    if not dlp_repo["passed"] or not dlp_reports["passed"]:
        raise RuntimeError(f"DLP violation detected: repo={dlp_repo['findings']} reports={dlp_reports['findings']}")

    return verdict


def _env_path(var_name: str) -> Path | None:
    raw = os.environ.get(var_name, "").strip()
    return Path(raw) if raw else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Everward Independent Commercial Readiness Acceptance Suite.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=REPO_ROOT / "reports" / "everward-commercial-readiness",
    )
    args = parser.parse_args(argv)
    verdict = run_suite(
        out_dir=args.out_dir,
        contextos_main=_env_path("EVERWARD_CONTEXTOS_MAIN_ROOT"),
        contextos_auton=_env_path("EVERWARD_CONTEXTOS_AUTON_CANDIDATE_ROOT"),
        contextos_remediated=_env_path("EVERWARD_CONTEXTOS_CANDIDATE_ROOT"),
        contextos_daily=_env_path("EVERWARD_CONTEXTOS_DAILY_CANDIDATE_ROOT"),
        funnel_main=_env_path("EVERWARD_FUNNEL_MAIN_ROOT"),
        funnel_auton=_env_path("EVERWARD_FUNNEL_AUTON_CANDIDATE_ROOT"),
        funnel_remediated=_env_path("EVERWARD_FUNNEL_CANDIDATE_ROOT"),
        vpc_main=_env_path("EVERWARD_VPC_MAIN_ROOT"),
        vpc_remediated=_env_path("EVERWARD_VPC_IAC_ROOT"),
        site_main=_env_path("EVERWARD_SITE_MAIN_ROOT"),
        site_remediated=_env_path("EVERWARD_SITE_ROOT"),
        vault_root=_env_path("EVERWARD_VAULT_ROOT"),
        hr_root=_env_path("EVERWARD_VAULT_HR_ROOT"),
        legal_root=_env_path("EVERWARD_VAULT_LEGAL_ROOT"),
        prospect_pack_dir=_env_path("EVERWARD_PROSPECT_PACK_DIR"),
    )
    print(json.dumps(verdict, indent=2, sort_keys=True))
    if "candidate_receipt" in verdict and not verdict["candidate_receipt"]["all_scenarios_passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
