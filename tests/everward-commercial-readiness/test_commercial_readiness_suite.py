"""Executable Pytest Suite for Everward Independent Commercial & Autonomous Operations Readiness.

Runs cleanly both:
  1. Standalone in clean-room GitHub Actions Linux CI (verifying independent construction math
     oracles, all 20 Customer Zero workflow classifications, 11 pods, 24 specialty-trade scenario
     specifications, three-tier committed black-box reports across origin/main, autonomous-ops, and
     remediated candidate OIDs, prioritized P0/P1/P2 defect register, and 7-Point Clean-Room DLP).
  2. Live against isolated multi-repo checkouts whenever EVERWARD_CONTEXTOS_CANDIDATE_ROOT is set.
"""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import re
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
SUITE_DIR = REPO_ROOT / "benchmarks" / "everward-commercial-readiness"
REPORTS_DIR = REPO_ROOT / "reports" / "everward-commercial-readiness"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from benchmarks.dlp_audit import audit_directory_for_leaks  # noqa: E402


def _load_suite_module(filename: str):
    path = SUITE_DIR / filename
    spec = importlib.util.spec_from_file_location(f"test_evw_cr_{path.stem}", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_lane1_covers_all_20_customer_zero_workflows_11_pods_and_three_tier_oids() -> None:
    l1 = _load_suite_module("lane1_acceptance.py")
    ids = [w["id"] for w in l1.INDEPENDENT_CZ_CLASSIFICATION]
    assert ids == [f"CZ-{i:02d}" for i in range(1, 21)]
    for w in l1.INDEPENDENT_CZ_CLASSIFICATION:
        assert w["independent_status"] in l1.VALID_STATES
        assert len(w["reason"]) >= 25
    assert len(l1.CANONICAL_11_PODS) == 11
    assert len(set(l1.CANONICAL_11_PODS)) == 11

    l1_report = json.loads((REPORTS_DIR / "lane1_customer_zero_and_pods.json").read_text(encoding="utf-8"))
    assert l1_report["total_customer_zero_workflows"] == 20
    assert l1_report["total_operational_pods"] == 11
    assert sum(l1_report["independent_classification_counts"].values()) == 20

    main_p = l1_report["origin_main_probe"]
    auton_p = l1_report["codex_autonomous_ops_probe"]
    rem_p = l1_report["codex_remediated_candidate_probe"]

    for probe in (main_p, auton_p, rem_p):
        assert re.fullmatch(r"[0-9a-f]{40}", probe["commit_oid"])

    # Verify truthful status progression vs origin/main over-claims
    assert main_p["customer_zero_audit"]["reported_counts"]["working"] >= 14
    assert auton_p["customer_zero_audit"]["reported_counts"]["working"] < 5
    assert rem_p["customer_zero_audit"]["reported_counts"]["working"] < 5
    assert rem_p["customer_zero_audit"]["reported_monthly_saas_avoided_usd"] is None

    # Verify autonomous_ops partial gaps vs remediated candidate closure
    assert auton_p["permissions_and_rbac"]["non_director_can_delete_work_item"] is True
    assert auton_p["ceremony_and_invalidation"]["superseded_quote_still_pending_in_ceremony"] is True
    assert auton_p["evidence_and_reconciliation"]["prov_empty_table_passes_open"] is True

    assert rem_p["pods_and_operations"]["expired_lease_recovery_verified"] is True
    assert rem_p["pods_and_operations"]["cold_start_monthly_close_healthy"] is True
    assert rem_p["pods_and_operations"]["recurring_billing_invoked_by_daemon"] is True
    assert rem_p["pods_and_operations"]["llm_skill_execution_in_daemon"] is False
    assert rem_p["permissions_and_rbac"]["non_director_can_unlock_locked_rfc"] is False
    assert rem_p["permissions_and_rbac"]["non_director_can_delete_work_item"] is False
    assert rem_p["permissions_and_rbac"]["non_director_can_revert_milestone"] is False
    assert rem_p["permissions_and_rbac"]["non_director_can_post_gl_journal"] is False
    assert rem_p["permissions_and_rbac"]["edge_hq_supports_rs256_jwks"] is True
    assert rem_p["ceremony_and_invalidation"]["superseded_quote_still_pending_in_ceremony"] is False
    assert rem_p["evidence_and_reconciliation"]["prov_receipt_deletion_blocked"] is True
    assert rem_p["evidence_and_reconciliation"]["gl_journal_mutation_blocked"] is True
    assert rem_p["evidence_and_reconciliation"]["chart_of_accounts_has_1050_tax_reserve"] is True


def test_lane2_independent_cent_level_masonry_and_g702_math_oracles_and_24_scenarios() -> None:
    l2 = _load_suite_module("contractor_scenarios.py")
    assert len(l2.SCENARIO_SPECS) == 24

    assert l2.half_up_div(30 * 15, 100) == 5
    assert l2.half_up_div(-30 * 15, 100) == -5

    tk = l2.independent_masonry_takeoff(material="block", gross_wall_sqft=18_400, openings_sqft=2_400, wythes=2)
    assert tk["net_area_sqft"] == 32_000
    assert tk["units_with_waste"] == 39_600
    assert tk["mortar_80lb_bags"] == 3_047

    ded_g702 = l2.independent_g702_payment(
        original_contract_cents=80_000_000,
        approved_change_deltas_cents=[-1_250_000],
        unsigned_change_deltas_cents=[1_425_000],
        line_items=[
            {"scheduled_cents": 80_000_000, "previous_cents": 30_000_000, "current_cents": 10_000_000, "stored_cents": 0},
            {"scheduled_cents": -1_250_000, "previous_cents": 0, "current_cents": -1_250_000, "stored_cents": 0},
        ],
        previous_certificates_cents=27_000_000,
        retainage_policy="flat",
        flat_retainage_bps=1000,
        disputed_holdback_cents=550_000,
    )
    assert ded_g702["revised_contract_cents"] == 78_750_000
    assert ded_g702["completed_and_stored_cents"] == 38_750_000
    assert ded_g702["retainage_cents"] == 3_875_000
    assert ded_g702["current_payment_due_cents"] == 7_325_000

    raised = False
    try:
        l2.independent_g702_payment(
            original_contract_cents=80_000_000,
            approved_change_deltas_cents=[],
            unsigned_change_deltas_cents=[],
            line_items=[{"scheduled_cents": 80_000_000, "previous_cents": 40_000_000, "current_cents": 20_500_000, "stored_cents": 0}],
            previous_certificates_cents=36_000_000,
            retainage_policy="retroactive_5pct",
            has_signed_surety_rider=False,
        )
    except ValueError:
        raised = True
    assert raised is True

    l2_report = json.loads((REPORTS_DIR / "lane2_contractor_scenarios.json").read_text(encoding="utf-8"))
    assert l2_report["scenarios_count"] == 24
    required_cats = {
        "messy_documents",
        "incomplete_bids",
        "conflicting_quantities",
        "retainage_changes",
        "partial_waivers",
        "duplicate_tickets",
        "disputed_amounts",
        "design_partner_and_personalization",
        "customer_ready_documents",
        "bid_submissions_and_mobile",
    }
    observed_cats = {s["category"] for s in l2_report["codex_remediated_candidate"]["scenarios"]}
    assert required_cats <= observed_cats
    assert l2_report["origin_main"]["scenarios_passed"] == 7
    assert l2_report["codex_autonomous_ops_candidate"]["scenarios_passed"] == 7
    assert l2_report["codex_remediated_candidate"]["scenarios_passed"] == 24


def test_lane3_sanitized_100_prospect_cohort_privacy_and_audit_metrics() -> None:
    l3_text = (REPORTS_DIR / "lane3_sanitized_cohort_audit.json").read_text(encoding="utf-8")
    l3 = json.loads(l3_text)
    assert l3["mode"] == "sanitized_full_100_cohort_audit"
    assert l3["dlp_sanitization"]["identifiable_records_committed"] == 0
    assert l3["dlp_sanitization"]["outreach_emails_sent"] == 0
    assert l3["dlp_sanitization"]["auto_send_enabled_count"] == 0
    assert l3["population_counts"]["qualified_top_100"] == 100
    assert l3["population_counts"]["duplicate_domains_in_top_100"] == 0
    assert l3["population_counts"]["duplicate_domains_across_all_145"] == 0
    assert l3["website_probe_integrity"]["http_403_waf_blocked_unparsed_count"] == 5
    assert l3["website_probe_integrity"]["false_broken_ssl_actually_https_redirect_count"] == 9
    assert l3["qualification_scoring_audit"]["pillar4_substring_inflated_count"] == 65
    assert len(l3["qualification_scoring_audit"]["sub_70_leads_after_word_boundary_fix"]) == 4
    assert "http://" not in l3_text and "https://" not in l3_text
    assert "@" not in l3_text


def test_lane4_commercial_rollover_ach_equity_and_cfo_haircut_audit() -> None:
    l4 = json.loads((REPORTS_DIR / "lane4_commercial_and_roi_audit.json").read_text(encoding="utf-8"))
    main_l4 = l4["origin_main"]
    auton_l4 = l4["codex_autonomous_ops_candidate"]
    rem_l4 = l4["codex_remediated_candidate"]

    assert main_l4["pricing_and_w1_rollover"]["caller_backdated_quote_date_bypasses_30d_expiry"] is True
    assert auton_l4["pricing_and_w1_rollover"]["day29_applied_quote_issues_expired_ach_mandate"] is True
    assert auton_l4["ach_settlement_and_returns"]["w1_credit_stranded_redeemed_after_pilot_ach_return"] is True
    assert auton_l4["equity_contribution_credits"]["sub_1000_usd_payment_awards_full_1000_tranche"] is True

    assert rem_l4["pricing_and_w1_rollover"]["w1_eligible_software_credit_cents"] == 320_000
    assert rem_l4["pricing_and_w1_rollover"]["w1_hosting_excluded_cents"] == 30_000
    assert rem_l4["pricing_and_w1_rollover"]["funnel_default_4900_rollover_rejected_by_contextos"] is True
    assert rem_l4["pricing_and_w1_rollover"]["caller_backdated_quote_date_bypasses_30d_expiry"] is False
    assert rem_l4["pricing_and_w1_rollover"]["day29_applied_quote_issues_expired_ach_mandate"] is False
    assert rem_l4["ach_settlement_and_returns"]["stripe_livemode_true_rejected"] is True
    assert rem_l4["ach_settlement_and_returns"]["w1_credit_stranded_redeemed_after_pilot_ach_return"] is False
    assert rem_l4["ach_settlement_and_returns"]["ach_5usd_processor_fee_improperly_reversed_on_return"] is False
    assert rem_l4["equity_contribution_credits"]["tranches_awarded_for_300_usd_receipt"] == 0
    assert rem_l4["equity_contribution_credits"]["tranches_awarded_for_cumulative_900_plus_900_usd"] == 1
    assert rem_l4["cfo_roi_and_value_justification"]["canonical_cfo_haircut_required"] == 0.50
    assert rem_l4["cfo_roi_and_value_justification"]["funnel_calculator_ts_multiplier"] == 0.50
    assert rem_l4["cfo_roi_and_value_justification"]["marketing_site_applies_50pct_haircut_to_seats"] is True
    assert rem_l4["cfo_roi_and_value_justification"]["net_day10_value_vs_6050_pilot_floor_cents"] == -537_075


def test_lane5_defect_register_schema_and_release_verdict() -> None:
    l5 = json.loads((REPORTS_DIR / "lane5_defect_register.json").read_text(encoding="utf-8"))
    verdict = json.loads((REPORTS_DIR / "commercial_readiness_verdict.json").read_text(encoding="utf-8"))
    assert verdict["release_recommendation"] == "NO-GO_FOR_EXTERNAL_REVENUE_AND_UNATTENDED_AUTONOMY"
    assert l5["defect_counts_by_severity"]["P0"] == 7
    assert l5["defect_counts_by_severity"]["P1"] == 13
    assert l5["defect_counts_by_severity"]["P2"] == 4
    assert l5["total_defects"] == 24

    required_fields = {
        "defect_id",
        "severity",
        "lane",
        "title",
        "repo_and_files",
        "status_on_origin_main",
        "status_on_codex_autonomous_ops",
        "status_on_codex_candidate",
        "reproduction_steps",
        "expected_behavior",
        "actual_behavior",
        "customer_impact",
        "owner_role",
        "executable_acceptance_criteria",
    }
    valid_owners = {"founder-architect", "security-director", "delivery-director"}
    for d in l5["defects"]:
        assert required_fields <= set(d.keys())
        assert d["severity"] in {"P0", "P1", "P2"}
        assert d["owner_role"] in valid_owners
        assert isinstance(d["reproduction_steps"], list) and len(d["reproduction_steps"]) >= 1
        assert len(d["executable_acceptance_criteria"]) >= 20


def test_clean_room_7point_dlp_zero_leaks_across_suite_and_reports() -> None:
    dlp_repo = audit_directory_for_leaks(REPO_ROOT)
    dlp_reports = audit_directory_for_leaks(REPO_ROOT, results_dir=REPORTS_DIR)
    assert dlp_repo["passed"] is True, f"Repo DLP findings: {dlp_repo['findings']}"
    assert dlp_reports["passed"] is True, f"Reports DLP findings: {dlp_reports['findings']}"


def test_optional_live_blackbox_reexecution_when_candidate_env_supplied() -> None:
    cand_env = os.environ.get("EVERWARD_CONTEXTOS_CANDIDATE_ROOT", "").strip()
    if not cand_env:
        return
    l2 = _load_suite_module("contractor_scenarios.py")
    live = l2.evaluate_contractor_scenarios(
        contextos_root=Path(cand_env),
        vpc_iac_root=Path(os.environ["EVERWARD_VPC_IAC_ROOT"]) if os.environ.get("EVERWARD_VPC_IAC_ROOT") else None,
        funnel_root=Path(os.environ["EVERWARD_FUNNEL_CANDIDATE_ROOT"]) if os.environ.get("EVERWARD_FUNNEL_CANDIDATE_ROOT") else None,
    )
    assert live["mode"] == "live_blackbox_execution"
    assert _load_suite_module("run_acceptance.py").passed_scenarios(live)


def _candidate_reports():
    def load(stem):
        return json.loads((REPORTS_DIR / (stem + ".json")).read_text(encoding="utf-8"))

    register = load("lane5_defect_register")
    heads = register["tested_commit_oids"]
    scenarios = load("lane2_contractor_scenarios")["codex_candidate"]
    return heads, scenarios, register


def test_candidate_gate_keeps_pending_commercial_p0s_separate_from_scenario_results():
    runner = _load_suite_module("run_acceptance.py")
    heads, scenarios, register = _candidate_reports()
    receipt = runner.candidate_receipt(heads, scenarios, register)
    assert receipt["all_scenarios_passed"] is True
    assert receipt["commercial_p0_holds"] == ["EVW-DEF-002", "EVW-DEF-005", "EVW-DEF-006"]
    assert receipt["release_authorized"] is False
    assert len(receipt["candidate_heads"]) == 4


def test_candidate_gate_rejects_missing_duplicate_failed_and_oracle_only_results():
    runner = _load_suite_module("run_acceptance.py")
    heads, scenarios, register = _candidate_reports()
    rows = scenarios["scenarios"]
    for change in (
        {"mode": "reference_oracle_only"},
        {"scenarios_passed": 23},
        {"scenarios_failed": 1},
        {"scenarios": rows[:-1]},
        {"scenarios": rows[:-1] + [rows[0]]},
        {"scenarios": rows[:-1] + [dict(rows[-1], verdict="FAIL")]},
    ):
        assert not runner.candidate_receipt(heads, scenarios | change, register)["all_scenarios_passed"]


def test_candidate_gate_rejects_mismatched_heads_and_missing_defects():
    import pytest

    runner = _load_suite_module("run_acceptance.py")
    heads, scenarios, register = _candidate_reports()
    key = "contextos_remediated_candidate"
    with pytest.raises(ValueError):
        runner.candidate_receipt(heads | {key: "a" * 40}, scenarios, register)
    with pytest.raises(ValueError):
        runner.candidate_receipt(heads, scenarios, register | {"defects": register["defects"][1:]})
    with pytest.raises(ValueError):
        runner.candidate_receipt(heads, scenarios, register | {"defects": register["defects"] * 2})
    short = heads | {key: heads[key][:8]}
    with pytest.raises(ValueError):
        runner.candidate_receipt(short, scenarios, register | {"tested_commit_oids": short})
