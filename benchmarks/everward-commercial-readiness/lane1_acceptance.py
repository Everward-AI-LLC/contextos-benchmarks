"""Lane 1 — Executable Black-Box Acceptance Suite for 20 Customer Zero Workflows & 11 Operational Pods.

Verifies scheduled persistence, expired-lease recovery, actual departmental work,
financial reconciliation, approval invalidation, RBAC permissions, W3C PROV-O & GL
evidence integrity, and truthful status reporting across origin/main and candidate checkouts.
"""

from __future__ import annotations

from pathlib import Path
import sqlite3
import sys
import tempfile
from typing import Any

VALID_STATES = frozenset({"working", "partial", "simulated", "missing", "blocked"})

# Independent black-box ground-truth classification of CZ-01..CZ-20 against external production commercial readiness
INDEPENDENT_CZ_CLASSIFICATION: tuple[dict[str, Any], ...] = (
    {
        "id": "CZ-01",
        "department": "00-Company-Core",
        "independent_status": "partial",
        "reason": "Local SoD, RBAC (remediated in 7646cd62), RS256 Edge-HQ code, and PROV triggers work offline, but Cloud HQ (hq.everward.ai) is undeployed until M2.",
    },
    {
        "id": "CZ-02",
        "department": "00-Company-Core",
        "independent_status": "partial",
        "reason": "7-step state machine works locally, but real filings are gated on 2027-01-02 (M1) and STEP-02 still references air-gapped Entity D ($328 vs $164 copy block).",
    },
    {
        "id": "CZ-03",
        "department": "00-Company-Core",
        "independent_status": "working",
        "reason": "7-Gate Vault Linter + Founder Alignment Check deterministically verify 1,338+ files and 566 skills across the 3-repo vault split with 0 DLP leaks.",
    },
    {
        "id": "CZ-04",
        "department": "10-Finance",
        "independent_status": "partial",
        "reason": "Dual-book Cash/ASC-606 ledger, M-1 bridge, CoA 1050, RBAC, and append-only GL triggers verify locally (7646cd62), pending live bank/CPA production cutover.",
    },
    {
        "id": "CZ-05",
        "department": "10-Finance",
        "independent_status": "partial",
        "reason": "Deterministic IRC 195/709, 174A, 199A & 280A(g) calculators bind SHA-256 PROV receipts locally, but lack external CPA sign-off (SBG-15).",
    },
    {
        "id": "CZ-06",
        "department": "10-Finance",
        "independent_status": "simulated",
        "reason": "ach.py hard-rejects livemode=True; bank reconciliation ingests manual uploaded JSON statements only without live Stripe or Mercury API connectivity.",
    },
    {
        "id": "CZ-07",
        "department": "20-Growth-Sales",
        "independent_status": "simulated",
        "reason": "Git repos use synthetic .example fixtures; private 100-lead Gemini pack retains 14 unparsed/misflagged HTTP probes and 65 substring-inflated Pillar-4 scores.",
    },
    {
        "id": "CZ-08",
        "department": "20-Growth-Sales",
        "independent_status": "partial",
        "reason": "Quote API, 2-director SoD, and atomic ceremony superseding verify on 7646cd62, but /customer-zero/quote-review remains local rehearsal UI without live checkout.",
    },
    {
        "id": "CZ-09",
        "department": "20-Growth-Sales",
        "independent_status": "partial",
        "reason": "SQLite discovery booking works locally, but lacks live external calendar sync, public prospect self-service hosting, and end-to-end production scheduling.",
    },
    {
        "id": "CZ-10",
        "department": "25-Brand-Marketing",
        "independent_status": "working",
        "reason": "Deterministic Brand-DNA compiler and 7-Point Clean-Room DLP redactor/anonymizer execute cleanly offline with zero leaks.",
    },
    {
        "id": "CZ-11",
        "department": "20-Growth-Sales",
        "independent_status": "blocked",
        "reason": "Entity B is unformed until M4; outbound airlock is hard-locked (0 sent); raw preview List-Unsubscribe headers omit HMAC tokens and 29/100 offline drafts are held.",
    },
    {
        "id": "CZ-12",
        "department": "30-Delivery-Ops",
        "independent_status": "partial",
        "reason": "3-card Mini-Vault & 1-pass comment cap work in SQLite, but remain offline without deployed client portal hosting or vertical-matched cohort regeneration.",
    },
    {
        "id": "CZ-13",
        "department": "30-Delivery-Ops",
        "independent_status": "partial",
        "reason": "All 24 specialty-trade masonry/G702 scenarios pass offline on remediated candidate 7646cd62/8b82b6ab/c9f60819 (7/24 on main), pending merge and Deployment #0 validation.",
    },
    {
        "id": "CZ-14",
        "department": "40-HR-People",
        "independent_status": "partial",
        "reason": "design-partner-rw $0 lock and cumulative $1,000 Class B-Rev tranche math verify on 7646cd62, pending formed LLC cap-table ratification in M1.",
    },
    {
        "id": "CZ-15",
        "department": "40-HR-People",
        "independent_status": "partial",
        "reason": "Standalone DOL 6-factor CLI exists in isolated everward-vault-hr, but remains unwired from ContextOS contractor payout runtime gates.",
    },
    {
        "id": "CZ-16",
        "department": "50-Legal-IP",
        "independent_status": "partial",
        "reason": "Clean-room templates & deterministic redline scanner exist in everward-vault-legal, but remain unreviewed by licensed counsel (SBG-15).",
    },
    {
        "id": "CZ-17",
        "department": "60-Security-Lab",
        "independent_status": "blocked",
        "reason": "export_ciso_fastpass_bundle.py raises RuntimeError until deployed signed OCI/Cosign runtime evidence exists.",
    },
    {
        "id": "CZ-18",
        "department": "60-Security-Lab",
        "independent_status": "blocked",
        "reason": "Container/ECS parity fixed in c9f60819, but AWS production remains explicitly locked behind missing Python PostgreSQL 18 RLS driver and undeployed cloud stack.",
    },
    {
        "id": "CZ-19",
        "department": "70-Incubator-Ventures",
        "independent_status": "simulated",
        "reason": "9-pod venture incubator & 60/60 certification evaluate deterministic Python f-string templates against self-authored keyword prompts offline.",
    },
    {
        "id": "CZ-20",
        "department": "80-Skills-Registry",
        "independent_status": "partial",
        "reason": "566 skills pass 7-Gate lint and FTS5 routing, but 0 SKILL.md or ROLE.md dossiers execute via an LLM inside AgenticCompanyDaemon.",
    },
)

CANONICAL_11_PODS: tuple[str, ...] = (
    "00-executive-pmo",
    "10-finance-tax-credits",
    "11-ledger-and-close-accountant",
    "12-tax-shield-and-rd-substantiator",
    "13-revops-billing-and-equity-tieout",
    "14-treasury-finops-and-cpa-packager",
    "20-revops-and-stealth-web-funnel",
    "30-platform-and-noncoder-factory",
    "60-security-lab-and-quorum",
    "70-sleep-time-curator",
    "75-incubator-pod",
)


def _boot_isolated_app(contextos_root: Path, vault_root: Path, hr_root: Path, legal_root: Path, state_dir: Path):
    src = str(contextos_root / "src")
    for mod_name in [k for k in sys.modules if k == "contextos" or k.startswith("contextos.")]:
        sys.modules.pop(mod_name, None)
    if src in sys.path:
        sys.path.remove(src)
    sys.path.insert(0, src)
    from contextos.config import ContextOSConfig
    from contextos.server import ContextOSApp

    cfg = ContextOSConfig(vault_root=vault_root, hr_root=hr_root, legal_root=legal_root, state_dir=state_dir)
    return ContextOSApp(cfg)


def probe_contextos_checkout(
    *,
    label: str,
    commit_oid: str,
    contextos_root: Path,
    vault_root: Path,
    hr_root: Path,
    legal_root: Path,
) -> dict[str, Any]:
    """Run black-box runtime probes against an isolated ContextOS checkout."""
    with tempfile.TemporaryDirectory(prefix=f"carbon-lane1-{label}-") as tmp:
        state_dir = Path(tmp) / "state"
        state_dir.mkdir(parents=True, exist_ok=True)
        app = _boot_isolated_app(contextos_root, vault_root, hr_root, legal_root, state_dir)

        # 1. Truthful Status Reporting Probe (run_20_workflow_audit)
        cz_audit = app.customer_zero.run_20_workflow_audit(actor_role="founder-architect")
        reported_by_id = {w["id"]: w["classification"] for w in cz_audit["workflows"]}
        overclaimed = []
        for spec in INDEPENDENT_CZ_CLASSIFICATION:
            rep = reported_by_id.get(spec["id"])
            if rep == "working" and spec["independent_status"] != "working":
                overclaimed.append({"id": spec["id"], "reported": rep, "independent": spec["independent_status"]})

        # 2. 11-Pod Routing, Persistence, Lease Recovery & Actual Departmental Work Probe
        daemon_status = app.daemon.get_status()
        registered_pods = [p["pod_id"] for p in daemon_status["pods"]]
        has_durable_ops_queue = hasattr(app.daemon, "operations")
        lease_recovery_verified = False
        cold_start_monthly_close_healthy = False
        recurring_billing_invoked_by_daemon = False

        from contextos import agentic_company_daemon as acd_mod

        routed_event_pods = {v[0] for v in acd_mod.EVENT_ROUTING_TABLE.values()}
        scheduled_pods: set[str] = set()
        if has_durable_ops_queue:
            from contextos import operations as ops_mod

            for cad_plan in ops_mod.SCHEDULE.values():
                for prefix, _ in cad_plan:
                    scheduled_pods.add(app.daemon.operations.pods[prefix])
            app.daemon.operations.enqueue("nightly", "2026-12-28", "founder-architect")
            claimed = app.daemon.operations.claim("nightly:2026-12-28")
            if claimed is not None:
                jid, old_tok = claimed
                with app.store.atomic() as conn:
                    conn.execute("UPDATE operations_jobs SET expires = 0 WHERE job_id = ?", (jid,))
                reclaimed = app.daemon.operations.claim("nightly:2026-12-28")
                if reclaimed is not None and reclaimed[0] == jid and reclaimed[1] != old_tok:
                    lease_recovery_verified = bool(app.daemon.operations.execute(*reclaimed))
            mc_res = app.daemon.run_tick("monthly_close", actor_role="founder-architect", period_key="2026-12-28")
            cold_start_monthly_close_healthy = bool(mc_res.get("healthy"))
            ops_src = Path(ops_mod.__file__).read_text(encoding="utf-8")
            recurring_billing_invoked_by_daemon = (
                "recurring.run_due" in ops_src
                or "recognize_due" in ops_src
                or "service_due" in ops_src
            )
        else:
            scheduled_pods = {
                "70-sleep-time-curator",
                "60-security-lab-and-quorum",
                "00-executive-pmo",
                "20-revops-and-stealth-web-funnel",
                "10-finance-tax-credits",
                "11-ledger-and-close-accountant",
                "12-tax-shield-and-rd-substantiator",
                "14-treasury-finops-and-cpa-packager",
            }
            mc_res = app.daemon.run_tick("monthly_close", actor_role="founder-architect", period_key="2026-12-28")
            cold_start_monthly_close_healthy = bool(mc_res.get("healthy"))
            acd_src = Path(acd_mod.__file__).read_text(encoding="utf-8")
            recurring_billing_invoked_by_daemon = "recurring.run_due" in acd_src or "recognize_due" in acd_src

        unreachable_pods = sorted(set(CANONICAL_11_PODS) - (scheduled_pods | routed_event_pods))

        # Check whether any SKILL.md or ROLE.md dossiers are executed via an LLM inside AgenticCompanyDaemon/Operations
        acd_full_src = Path(acd_mod.__file__).read_text(encoding="utf-8")
        ops_full_src = Path(ops_mod.__file__).read_text(encoding="utf-8") if has_durable_ops_queue else ""
        llm_skill_execution_in_daemon = any(
            tok in (acd_full_src + ops_full_src)
            for tok in ("ChatCompletion", "messages.create", "generate_content", "invoke_model")
        )

        # 3. Ceremony Approval Invalidation & RFC Approval Crash Probe
        q1 = app.customer_zero.create_quote(
            {
                "company_name": "Acme Masonry Test Corp",
                "tenant_id": "tenant-ceremony-probe",
                "scope_title": "10-Day Masonry Pilot",
                "line_items": [{"label": "Edition I Pilot", "amount_cents": 650_000}],
            },
            actor_role="delivery-director",
        )
        queue_before = app.daemon.list_ceremony_queue(actor_role="founder-architect")
        q1_card = next((c for c in queue_before["cards"] if c["source_ref"] == f"quote:{q1['quote_id']}"), None)
        with app.store.atomic() as conn:
            app.customer_zero.journey.supersede(conn, q1["quote_id"])
            card_row = conn.execute(
                "SELECT status FROM ceremony_human_go_cards WHERE source_ref = ?",
                (f"quote:{q1['quote_id']}",),
            ).fetchone()
            superseded_inside_transaction = bool(
                q1_card and q1_card["status"] == "pending" and card_row and card_row[0] == "superseded"
            )
        queue_after_supersede = app.daemon.list_ceremony_queue(actor_role="founder-architect")
        q1_card_after = next(
            (c for c in queue_after_supersede["cards"] if c["source_ref"] == f"quote:{q1['quote_id']}"),
            None,
        )
        superseded_quote_still_pending_in_ceremony = bool(q1_card_after and q1_card_after["status"] == "pending")

        rfc_ceremony_crash = False
        app.board_os.create_rfc(
            {"rfc_id": "RFC-999", "title": "Probe RFC Ceremony Ratification", "summary": "Black-box ceremony probe"},
            actor_role="founder-architect",
        )
        q_rfc = app.daemon.list_ceremony_queue(actor_role="security-director")
        rfc_card = next((c for c in q_rfc["cards"] if c["source_ref"].startswith("rfc:RFC-999")), None)
        if rfc_card is not None:
            decide_payload: dict[str, Any] = {
                "card_id": rfc_card["card_id"],
                "decision": "approve",
                "expected_payload_sha256": rfc_card["payload_sha256"],
            }
            if "review_sha256" in rfc_card:
                decide_payload["review_sha256"] = rfc_card["review_sha256"]
            try:
                app.daemon.decide_ceremony_card(decide_payload, actor_role="security-director")
            except AttributeError:
                rfc_ceremony_crash = True

        # 4. Permissions & RBAC Probe (non-director 'design-partner-rw')
        non_director_can_unlock_locked_rfc = False
        rfcs_all = app.board_os.list_rfcs()["rfcs"]
        locked_rfc = next((r for r in rfcs_all if r["status"] == "LOCKED"), None)
        if locked_rfc is not None:
            try:
                app.board_os.ratify_or_update_rfc(
                    locked_rfc["rfc_id"],
                    {"status": "in_review", "expected_version": locked_rfc["version"]},
                    actor_role="design-partner-rw",
                )
                non_director_can_unlock_locked_rfc = True
            except Exception:
                non_director_can_unlock_locked_rfc = False

        non_director_can_delete_work_item = False
        items_all = app.board_os.list_work_items()["work_items"]
        if items_all:
            try:
                app.board_os.delete_work_item(items_all[0]["item_id"], actor_role="design-partner-rw")
                non_director_can_delete_work_item = True
            except Exception:
                non_director_can_delete_work_item = False

        non_director_can_revert_milestone = False
        ms_all = app.board_os.list_roadmap()["milestones"]
        if ms_all:
            try:
                app.board_os.verify_or_update_milestone(
                    ms_all[0]["milestone_id"],
                    {"status": "not_started"},
                    actor_role="design-partner-rw",
                )
                non_director_can_revert_milestone = True
            except Exception:
                non_director_can_revert_milestone = False

        non_director_can_post_gl_journal = False
        try:
            app.finance.post_journal_entry(
                "ENTITY_A",
                [
                    {"account_code": "1010", "debit_cents": 100, "credit_cents": 0},
                    {"account_code": "4010", "debit_cents": 0, "credit_cents": 100},
                ],
                memo="RBAC black-box probe",
                actor_oid="design-partner-rw",
            )
            non_director_can_post_gl_journal = True
        except Exception:
            non_director_can_post_gl_journal = False

        edge_worker_path = contextos_root / "edge-hq" / "worker.mjs"
        edge_hq_supports_rs256_jwks = False
        if edge_worker_path.is_file():
            edge_src = edge_worker_path.read_text(encoding="utf-8")
            edge_hq_supports_rs256_jwks = "RS256" in edge_src and "certs" in edge_src

        # 5. PROV-O & GL Journal Append-Only Tamper Integrity Probe
        prov_valid_before = bool(app.store.verify_prov_chain())
        prov_receipt_deletion_blocked = False
        prov_empty_table_passes_open = False
        with app.store._connect() as conn:
            try:
                conn.execute("DELETE FROM prov_receipts")
                prov_empty_table_passes_open = bool(app.store.verify_prov_chain())
            except sqlite3.Error:
                prov_receipt_deletion_blocked = True
                prov_empty_table_passes_open = False

        je_test = app.finance.post_journal_entry(
            "ENTITY_A",
            [
                {"account_code": "1010", "debit_cents": 500, "credit_cents": 0},
                {"account_code": "4010", "debit_cents": 0, "credit_cents": 500},
            ],
            memo="GL trigger probe",
            actor_oid="founder-architect",
        )
        gl_journal_mutation_blocked = False
        with app.store._connect() as conn:
            try:
                conn.execute("DELETE FROM finance_journal_entries WHERE entry_id = ?", (je_test["entry_id"],))
            except sqlite3.Error:
                gl_journal_mutation_blocked = True

        # 6. Financial Reconciliation Probe (CoA 1050 & recurring invoice bank statement matching)
        coa = app.finance.get_chart_of_accounts()["accounts"]
        has_coa_1050 = "1050" in coa
        se_file = contextos_root / "src" / "contextos" / "settlement_evidence.py"
        supports_recurring_invoice_reconciliation = se_file.is_file() and (
            "renewal_proof" in se_file.read_text(encoding="utf-8")
        )

    return {
        "checkout_label": label,
        "commit_oid": commit_oid,
        "customer_zero_audit": {
            "reported_counts": cz_audit["classification_counts"],
            "reported_monthly_saas_avoided_usd": cz_audit.get("monthly_saas_avoided_usd"),
            "overclaimed_working_count": len(overclaimed),
            "overclaimed_workflows": overclaimed,
        },
        "pods_and_operations": {
            "registered_pods_count": len(registered_pods),
            "has_durable_operations_queue": has_durable_ops_queue,
            "unreachable_pods": unreachable_pods,
            "expired_lease_recovery_verified": lease_recovery_verified,
            "cold_start_monthly_close_healthy": cold_start_monthly_close_healthy,
            "recurring_billing_invoked_by_daemon": recurring_billing_invoked_by_daemon,
            "llm_skill_execution_in_daemon": llm_skill_execution_in_daemon,
        },
        "ceremony_and_invalidation": {
            "superseded_inside_transaction": superseded_inside_transaction,
            "superseded_quote_still_pending_in_ceremony": superseded_quote_still_pending_in_ceremony,
            "rfc_ceremony_approve_attribute_error_crash": rfc_ceremony_crash,
        },
        "permissions_and_rbac": {
            "non_director_can_unlock_locked_rfc": non_director_can_unlock_locked_rfc,
            "non_director_can_delete_work_item": non_director_can_delete_work_item,
            "non_director_can_revert_milestone": non_director_can_revert_milestone,
            "non_director_can_post_gl_journal": non_director_can_post_gl_journal,
            "edge_hq_supports_rs256_jwks": edge_hq_supports_rs256_jwks,
        },
        "evidence_and_reconciliation": {
            "prov_valid_before_wipe": prov_valid_before,
            "prov_receipt_deletion_blocked": prov_receipt_deletion_blocked,
            "prov_empty_table_passes_open": prov_empty_table_passes_open,
            "gl_journal_mutation_blocked": gl_journal_mutation_blocked,
            "chart_of_accounts_has_1050_tax_reserve": has_coa_1050,
            "supports_recurring_invoice_reconciliation": supports_recurring_invoice_reconciliation,
        },
    }


def compile_lane1_report(
    *,
    main_probe: dict[str, Any] | None = None,
    auton_ops_probe: dict[str, Any] | None = None,
    remediated_candidate_probe: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ind_counts = {k: 0 for k in sorted(VALID_STATES)}
    for item in INDEPENDENT_CZ_CLASSIFICATION:
        ind_counts[item["independent_status"]] += 1
    primary_cand = remediated_candidate_probe or auton_ops_probe
    return {
        "schema_version": "everward-lane1-acceptance/v1",
        "total_customer_zero_workflows": len(INDEPENDENT_CZ_CLASSIFICATION),
        "total_operational_pods": len(CANONICAL_11_PODS),
        "independent_classification_counts": ind_counts,
        "independent_workflows": list(INDEPENDENT_CZ_CLASSIFICATION),
        "canonical_pods": list(CANONICAL_11_PODS),
        "origin_main_probe": main_probe,
        "codex_autonomous_ops_probe": auton_ops_probe,
        "codex_remediated_candidate_probe": remediated_candidate_probe,
        "codex_candidate_probe": primary_cand,
    }
