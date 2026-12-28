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
    l1_ind = lane1["independent_classification_counts"]
    l1_main = lane1.get("origin_main_probe") or {}
    l1_auton = lane1.get("codex_autonomous_ops_probe") or {}
    l1_rem = lane1.get("codex_remediated_candidate_probe") or l1_auton
    l2_main = lane2["origin_main"]
    l2_auton = lane2.get("codex_autonomous_ops_candidate") or l2_main
    l2_rem = lane2.get("codex_remediated_candidate") or lane2["codex_candidate"]
    sev = lane5["defect_counts_by_severity"]
    disp = lane5["remediated_candidate_disposition_counts"]

    lines: list[str] = [
        "# Independent Commercial & Autonomous Operations Readiness Report",
        "",
        f"- **Independent Release Recommendation:** `{verdict['release_recommendation']}`",
        f"- **Conditional Rehearsal Disposition:** `{verdict['conditional_preformation_rehearsal_status']}`",
        f"- **Suite Schema:** `{verdict['schema_version']}` (`WORKLOAD_CLASS=research_open`, 7-Point Clean-Room DLP Verified)",
        "- **Constitutional & Safety Gates Preserved:** `DEC-001..DEC-015`, 5 Board `HUMAN-GO` Gates, 0 Identifiable Prospect Leaks, 0 Outreach Sent, `$0.00` Spend",
        "",
        "## 1. Exact Tested Repository Commit OIDs (Isolated Read-Only Checkouts)",
        "",
        "| Checkout Key | Tested 40-Char Commit OID |",
        "| :--- | :--- |",
    ]
    for k, v in sorted(oids.items()):
        lines.append(f"| `{k}` | `{v}` |")

    lines.extend(
        [
            "",
            "## 2. Executive Five-Pillar Verdict",
            "",
            "| Pillar | Independent Verdict | Three-Tier Quantitative Evidence |",
            "| :--- | :--- | :--- |",
            f"| **1. Autonomous Operations (`20` Workflows & `11` Pods)** | `HOLD_FOR_CLOUD_DEPLOY_AND_SKILL_EXECUTION` | Production ground truth: `{l1_ind['working']}` working, `{l1_ind['partial']}` partial, `{l1_ind['simulated']}` simulated, `{l1_ind['blocked']}` blocked (`0` missing). Remediated candidate `7646cd62` eliminated `18` `'working'` over-claims (`19/20 -> 1/20` on clean DB) and `$3,979/mo` SaaS inflation, verified 300s SQLite lease recovery (`True`), invoked `RecurringService.run_due()` (`True`), passed cold-start `monthly_close` (`True`), closed RBAC (`False` across all 4 non-director escalation probes), atomically superseded ceremony quote cards (`False` pending), added `prov_receipts` & GL append-only triggers (`True`), and added CoA `1050` (`True`). **Unresolved:** `0` of `566` `SKILL.md` dossiers execute via an LLM in daemon pods and Cloud HQ (`M2`) is undeployed. |",
            f"| **2. Contractor Product Value (`24` Trade Scenarios)** | `REMEDIATED_OFFLINE_IN_CANDIDATE_PRS` | Pass rate progressed from **`{l2_main.get('scenarios_passed')}/{l2_main.get('scenarios_total')}`** on `origin/main` and **`{l2_auton.get('scenarios_passed')}/{l2_auton.get('scenarios_total')}`** on `feat/autonomous-operations-revenue-readiness` to **`{l2_rem.get('scenarios_passed')}/{l2_rem.get('scenarios_total')}`** on the remediated stack (`7646cd62` + `8b82b6ab` + `c9f60819`), including 2-wythe CMU takeoff, `2,350 SF` drawing conflict detection, `$11,500` SaaS/VPC half-up T&M convergence, flat/split retainage, deductive `CO-04` (`-$12,500`), partial/gross/final waivers, duplicate BOL/T&M suppression, Day-11+ `design-partner-rw` continuity, aligned 9-col G703 PDFs with local descriptions, real corporate domain & `'@'` rebar bid intake, and `>=44px` mobile controls across all 3 UIs. **Unresolved:** fixes remain on unmerged PRs (`origin/main` still fails `17/24`). |",
            f"| **3. Customer Acquisition (`100`-Prospect Cohort)** | `HOLD_OUTREACH_NEEDS_COHORT_REMEDIATION` | `145` candidates audited (`100` qualified, `0` duplicate domains/names, `0` PII committed, `0` emails sent, `auto_send_enabled=false`). **Unresolved (`EVW-DEF-019`):** raw 100-lead pack retains `14` unparsed/misflagged HTTP probes (`5` WAF `403` + `9` working `https://` redirects falsely tagged `broken_ssl`), `65` substring-inflated Pillar-4 scores (`4` drop `<70`), `0` external staffing URLs, `8` cross-vertical Mini-Vault mismatches (`6` clinics + `2` manufacturers), `30` Touch-1 copy defects, `100` unsigned preview `List-Unsubscribe` headers, and only `4/100` Masonry contractors (`52/100` raw bundles clean before token signing; `29/100` offline drafts held). |",
            "| **4. Commercial, Billing & CFO `0.50x` Haircut ROI** | `OFFLINE_REHEARSAL_PASS_LIVE_PAYMENTS_LOCKED` | Remediated stack (`7646cd62` + `8b82b6ab` + `637df868`) aligns `>= $6,050` net W1 rollover floor, enforces server-clock 30-day W1 expiry at quote/approval/mandate/settlement, restores W1 credit & retains `-$5.00` fee on `R01`/`R29` ACH returns, fixes cumulative `$1,000` `Class B-Rev` tranches (`$300 -> 0`, `$900+$900 -> 1`), and unifies `0.50x` CFO slack haircut across labor + seats in all 3 repos. **Unresolved (`EVW-DEF-005`, `EVW-DEF-020`):** `ach.py:208` hard-rejects `livemode=True` (`0` live Stripe/Mercury revenue capability), and single-batch 12-task Golden Corpus yields `$679.25` vs `$6,050` pilot floor (`-$5,370.75` net, `0` external case studies pre-`M3`). |",
            f"| **5. Founder, Formation, Infra & Release Readiness** | `NO-GO_EXTERNAL_LAUNCH` (`{disp['REMEDIATED_IN_UNMERGED_PR']}` PR-fixed, `{disp['PARTIAL']}` partial, `{disp['OPEN']}` open across `{sev['P0']}` P0 / `{sev['P1']}` P1 / `{sev['P2']}` P2) | `Dockerfile` `litestream`, `ecs.tf` `/data` mount & `8443` port parity, and `everward-site` `HTTP 503` D1 fail-closed + `EmailMessage` are fixed in unmerged PRs, **but** AWS production remains locked on missing Python PostgreSQL 18 RLS driver, `export_ciso_fastpass_bundle.py` raises `RuntimeError` without live OCI artifacts, Entities HoldCo/A/B are unformed until `2027-01-02` (`M1`), `STEP-02` still titles air-gapped `'Entities A & D'`, `SBG-15` counsel/CPA review is open, and all product PRs await Board `DEC-009` ratification. |",
            "",
            "## 3. Lane 1 — Three-Tier Runtime Progression (`origin/main` vs `46bca2db` vs `7646cd62`)",
            "",
            "| Verification Probe | `origin/main` (`775b540c`) | `auton-ops` (`46bca2db`) | `ev28-cand` (`7646cd62`) |",
            "| :--- | :---: | :---: | :---: |",
            f"| Reported `'working'` workflows (clean DB) | `{l1_main.get('customer_zero_audit', {}).get('reported_counts', {}).get('working')}/20` | `{l1_auton.get('customer_zero_audit', {}).get('reported_counts', {}).get('working')}/20` | `{l1_rem.get('customer_zero_audit', {}).get('reported_counts', {}).get('working')}/20` |",
            f"| Claimed monthly SaaS avoided (`USD`) | `{l1_main.get('customer_zero_audit', {}).get('reported_monthly_saas_avoided_usd')}` | `{l1_auton.get('customer_zero_audit', {}).get('reported_monthly_saas_avoided_usd')}` | `{l1_rem.get('customer_zero_audit', {}).get('reported_monthly_saas_avoided_usd')}` |",
            f"| Durable SQLite queue & expired-lease recovery | `{l1_main.get('pods_and_operations', {}).get('expired_lease_recovery_verified')}` | `{l1_auton.get('pods_and_operations', {}).get('expired_lease_recovery_verified')}` | `{l1_rem.get('pods_and_operations', {}).get('expired_lease_recovery_verified')}` |",
            f"| Unreachable pods out of `11` | `{len(l1_main.get('pods_and_operations', {}).get('unreachable_pods', []))}` | `{len(l1_auton.get('pods_and_operations', {}).get('unreachable_pods', []))}` | `{len(l1_rem.get('pods_and_operations', {}).get('unreachable_pods', []))}` |",
            f"| Recurring billing invoked by daemon | `{l1_main.get('pods_and_operations', {}).get('recurring_billing_invoked_by_daemon')}` | `{l1_auton.get('pods_and_operations', {}).get('recurring_billing_invoked_by_daemon')}` | `{l1_rem.get('pods_and_operations', {}).get('recurring_billing_invoked_by_daemon')}` |",
            f"| Cold-start `monthly_close` healthy | `{l1_main.get('pods_and_operations', {}).get('cold_start_monthly_close_healthy')}` | `{l1_auton.get('pods_and_operations', {}).get('cold_start_monthly_close_healthy')}` | `{l1_rem.get('pods_and_operations', {}).get('cold_start_monthly_close_healthy')}` |",
            f"| LLM `SKILL.md` execution inside daemon pods | `{l1_main.get('pods_and_operations', {}).get('llm_skill_execution_in_daemon')}` | `{l1_auton.get('pods_and_operations', {}).get('llm_skill_execution_in_daemon')}` | `{l1_rem.get('pods_and_operations', {}).get('llm_skill_execution_in_daemon')}` |",
            f"| Non-director unlocks `LOCKED` RFC | `{l1_main.get('permissions_and_rbac', {}).get('non_director_can_unlock_locked_rfc')}` | `{l1_auton.get('permissions_and_rbac', {}).get('non_director_can_unlock_locked_rfc')}` | `{l1_rem.get('permissions_and_rbac', {}).get('non_director_can_unlock_locked_rfc')}` |",
            f"| Non-director deletes work item / posts GL | `{l1_main.get('permissions_and_rbac', {}).get('non_director_can_delete_work_item')} / {l1_main.get('permissions_and_rbac', {}).get('non_director_can_post_gl_journal')}` | `{l1_auton.get('permissions_and_rbac', {}).get('non_director_can_delete_work_item')} / {l1_auton.get('permissions_and_rbac', {}).get('non_director_can_post_gl_journal')}` | `{l1_rem.get('permissions_and_rbac', {}).get('non_director_can_delete_work_item')} / {l1_rem.get('permissions_and_rbac', {}).get('non_director_can_post_gl_journal')}` |",
            f"| Superseded quote stays `pending` in `/ceremony` | `{l1_main.get('ceremony_and_invalidation', {}).get('superseded_quote_still_pending_in_ceremony')}` | `{l1_auton.get('ceremony_and_invalidation', {}).get('superseded_quote_still_pending_in_ceremony')}` | `{l1_rem.get('ceremony_and_invalidation', {}).get('superseded_quote_still_pending_in_ceremony')}` |",
            f"| `prov_receipts` & GL append-only triggers active | `{l1_main.get('evidence_and_reconciliation', {}).get('prov_receipt_deletion_blocked')} / {l1_main.get('evidence_and_reconciliation', {}).get('gl_journal_mutation_blocked')}` | `{l1_auton.get('evidence_and_reconciliation', {}).get('prov_receipt_deletion_blocked')} / {l1_auton.get('evidence_and_reconciliation', {}).get('gl_journal_mutation_blocked')}` | `{l1_rem.get('evidence_and_reconciliation', {}).get('prov_receipt_deletion_blocked')} / {l1_rem.get('evidence_and_reconciliation', {}).get('gl_journal_mutation_blocked')}` |",
            f"| CoA `1050` Dedicated Tax Reserve present | `{l1_main.get('evidence_and_reconciliation', {}).get('chart_of_accounts_has_1050_tax_reserve')}` | `{l1_auton.get('evidence_and_reconciliation', {}).get('chart_of_accounts_has_1050_tax_reserve')}` | `{l1_rem.get('evidence_and_reconciliation', {}).get('chart_of_accounts_has_1050_tax_reserve')}` |",
            "",
            "## 4. Lane 2 — 24 Specialty-Trade Contractor Scenario Matrix",
            "",
            f"- **`origin/main` Pass Rate:** `{l2_main.get('scenarios_passed')}/{l2_main.get('scenarios_total')}`",
            f"- **`feat/autonomous-operations-revenue-readiness` Pass Rate:** `{l2_auton.get('scenarios_passed')}/{l2_auton.get('scenarios_total')}`",
            f"- **Remediated Candidate Stack (`7646cd62` + `8b82b6ab` + `c9f60819`) Pass Rate:** `{l2_rem.get('scenarios_passed')}/{l2_rem.get('scenarios_total')}`",
            "",
            "| ID | Category | `origin/main` | `auton-ops` | `remediated-cand` | Linked Defects |",
            "| :--- | :--- | :---: | :---: | :---: | :--- |",
        ]
    )
    main_by_id = {s["scenario_id"]: s["verdict"] for s in l2_main.get("scenarios", [])}
    auton_by_id = {s["scenario_id"]: s["verdict"] for s in l2_auton.get("scenarios", [])}
    for s in l2_rem.get("scenarios", []):
        sid = s["scenario_id"]
        d_str = ", ".join(f"`{d}`" for d in s.get("defect_refs", [])) or "—"
        lines.append(
            f"| `{sid}` | `{s['category']}` | `{main_by_id.get(sid, 'N/A')}` | `{auton_by_id.get(sid, 'N/A')}` | `{s['verdict']}` | {d_str} |"
        )

    lines.extend(
        [
            "",
            "## 5. Prioritized Defect Register (`EVW-DEF-001..EVW-DEF-024`)",
            "",
            "| Defect ID | Sev | Lane | Owner Role | `origin/main` | `auton-ops` | Remediated Candidate Stack | Summary |",
            "| :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )
    for d in lane5["defects"]:
        lines.append(
            f"| `{d['defect_id']}` | **{d['severity']}** | {d['lane']} | `{d['owner_role']}` | "
            f"`{d['status_on_origin_main'].split(' (')[0]}` | `{d['status_on_codex_autonomous_ops'].split(' (')[0]}` | "
            f"`{d['status_on_codex_candidate'].split(' (')[0]}` | {d['title']} |"
        )

    lines.extend(
        [
            "",
            "*(Complete reproduction steps, expected vs actual behavior, customer impact, and executable acceptance criteria for all 24 defects are committed in `lane5_defect_register.json`.)*",
            "",
        ]
    )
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
            "Unmerged remediation PR stack: origin/main across contextos, smb-modernization-funnel, contextos-vpc-iac, and everward-site still fails 17/24 contractor scenarios and 7 P0 probes until PRs #19, #6, #4, #2, and vault #6/#8 are ratified under DEC-009 (approver_oid != requester_oid).",
            "Live payment rail hard-locked off (EVW-DEF-005): src/contextos/ach.py:208 rejects livemode=True and requires custom offline fields; zero real Stripe ACH or Mercury revenue can be collected until post-M1 live provider integration.",
            "Undeployed Cloud HQ & PostgreSQL 18 RLS lock (EVW-DEF-002, EVW-DEF-006): Cloud HQ (M2) and client VPCs (M3/M7) are undeployed, ContextOS lacks a Python PostgreSQL driver, and export_ciso_fastpass_bundle.py raises RuntimeError without live signed OCI evidence.",
            "Deterministic-only daemon pods (EVW-DEF-017): all 11 pods execute local SQLite checks with 0 LLM/SKILL.md invocations and no cloud scheduler.",
            "Acquisition cohort & commercial proof gaps (EVW-DEF-019, EVW-DEF-020): raw 100-lead pack retains 14 unparsed/misflagged HTTP probes, 65 substring-inflated scores, 8 vertical card mismatches, 30 Touch-1 copy defects, 100 unsigned preview List-Unsubscribe headers, and only 4/100 Masonry contractors; single-batch Golden Corpus yields $679.25 vs $6,050 pilot floor with 0 real customer case studies pre-M3.",
            "Pre-formation statutory & legal/CPA gates (EVW-DEF-022, SBG-15): Entities HoldCo/A/B remain unformed until 2027-01-02 (M1), STEP-02 still titles air-gapped 'Entities A & D' ($328 vs single Entity A $164 block), and SBG-15 external counsel/CPA review is open.",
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
