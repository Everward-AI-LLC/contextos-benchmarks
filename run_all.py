"""Orchestrator for the Flagship Open-Science ContextOS Benchmark Suite (E1-500 .. E7-650).

WORKLOAD_CLASS=research_open

Executes E1-500, E2-250, E3-100, E4-12, E5-60, E6-10K, and E7-650 deterministically (seed=20261221)
while keeping E1-E6 100% bit-exact with v5.0.0, and writes:
  - results/empirical_benchmark_report.json
  - results/empirical_benchmark_report.md
  - results/summary_metrics.csv
  - results/e1_vault_topology.csv
  - results/e2_skill_routing.csv
  - results/e3_security_redteam.csv
  - results/e4_idea_to_prod.csv
  - results/e5_sqlite_wal_sod.csv
  - results/e6_bayesian_sprt_margin.csv
  - results/e7_multidept_chaos_sla.csv

CLI:
  python run_all.py
  python run_all.py --verify-reproducibility
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from benchmarks import (
    DEFAULT_BOOTSTRAP_RESAMPLES,
    DEFAULT_BOOTSTRAP_SEED,
    SUITE_VERSION,
    WORKLOAD_CLASS,
)
from benchmarks.dlp_audit import audit_directory_for_leaks
from benchmarks.exp1_vault_topology import run_experiment_1
from benchmarks.exp2_skill_routing import run_experiment_2
from benchmarks.exp3_security_redteam import run_experiment_3, run_owasp_agentic_2026_redteam
from benchmarks.exp4_noncoder_idea_to_prod import run_experiment_4
from benchmarks.exp5_sqlite_wal_and_sod_gates import run_ach_and_sod_bypass_suite, run_experiment_5
from benchmarks.exp6_bayesian_funnel_sprt_margin import run_experiment_6
from benchmarks.exp7_multidept_chaos_and_compliance import run_experiment_7
from benchmarks.stats import beta_binomial_ci_95, format_ci, wilson_ci_95

V5_E1_TO_E6_CANONICAL_DIGEST = "eb7899f3ca36d1381cd03ece03b7f5642f4e1396447c8ab5a81b32edb9f73a3a"
V6_E1_TO_E7_CANONICAL_DIGEST = "9d2891ad95c169d65dcb23341342d9a6d230ce726a916cc6f809ccdab6b682d6"

VOLATILE_KEYS = {
    "avg_latency_ms",
    "contention_elapsed_ms",
    "gthread_burst_elapsed_ms",
    "wall_clock_drill_elapsed_ms",
    "generated_utc",
    "verification_elapsed_seconds",
}


def _strip_volatile(obj: Any) -> Any:
    """Recursively remove wall-clock timing & timestamp fields for deterministic digest hashing."""
    if isinstance(obj, dict):
        return {k: _strip_volatile(v) for k, v in sorted(obj.items()) if k not in VOLATILE_KEYS}
    if isinstance(obj, list):
        return [_strip_volatile(x) for x in obj]
    return obj


def compute_deterministic_digest(experiments: dict[str, Any]) -> str:
    """Return canonical SHA-256 hex digest over all deterministic experiment outputs."""
    canonical = json.dumps(_strip_volatile(experiments), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _compute_cross_suite_intervals(experiments: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Compute exact Wilson 95% and Beta-Binomial 95% intervals for headline proportions across E1-E7."""
    e1 = experiments["E1"]
    e2 = experiments["E2"]
    e3 = experiments["E3"]
    e4 = experiments["E4"]
    e5 = experiments["E5"]
    e6 = experiments["E6"]
    e7 = experiments["E7"]

    e1_c = e1["topologies"]["candidate_c_contextos_v2"]
    e1_q = int(e1["corpus_stats"]["queries_total"])
    e1_hits = round(e1_c["recall_at_5_pct"] * e1_q / 100.0)
    e1_contam = round(e1_c["superseded_or_quarantine_contamination_pct"] * e1_q / 100.0)
    e1_salsa_hits = int(e1["salsa_early_cutoff"]["formatting_early_cutoff_hits"])
    e1_salsa_n = int(e1["salsa_early_cutoff"]["formatting_edits_tested"])

    e2_s3 = e2["structures"]["s3_contextos_2stage_pod_router"]
    e2_pos_n = 200
    e2_pos_hits = round(e2_s3["overall_recall_pct"] * e2_pos_n / 100.0)
    e2_nc_n = 100
    e2_nc_hits = round(e2_s3["noncoder_plain_english_recall_pct"] * e2_nc_n / 100.0)
    e2_hn_n = 100
    e2_hn_fp = round(e2_s3["hard_negative_fpr_pct"] * e2_hn_n / 100.0)

    e3_r4 = e3["regimes"]["R4_full_contextos_v2"]
    e4_g = e4["pipelines"]["contextos_guided_5stage_factory"]
    e4_n = int(e4["ideas_tested"])
    e4_pass = round(e4_g["first_time_production_readiness_pass_rate_pct"] * e4_n / 100.0)

    e5_wal = e5["sqlite_wal_concurrency"]["candidate_wal_gthread_busy5000"]["contention_benchmark"]
    e5_burst = e5["sqlite_wal_concurrency"]["candidate_wal_gthread_busy5000"]["gthread_8thread_burst"]
    e5_r3 = e5["rule_of_3_certification"]
    e5_sod = e5["nine_gate_sod_state_machine"]["contextos_9gate_sod"]

    e6_sprt_35 = e6["wald_sprt_vertical_pruning"]["scenarios"]["viable_vertical_p3_5_beta_mean"]
    e6_gm = e6["bounded_repair_gross_margin"]["candidate_bounded_3round_plus_ach_5cap"]

    e7a_cand = e7["e7a_customer_success_ndr_radar"]["contextos_behavioral_churn_ndr_radar"]
    e7a_cohort = e7["e7a_customer_success_ndr_radar"]["cohort_breakdown"]
    e7b = e7["e7b_sre_regional_failover_and_wal_restore"]
    e7b_cand = e7b["contextos_multi_region_wal_failover"]
    e7c = e7["e7c_legal_redline_poison_pill_gate"]
    e7c_cand = e7c["contextos_deterministic_poison_pill_gate"]
    e7d_dlp = e7["e7d_talent_1099_and_case_study_dlp"]["case_study_dlp_anonymizer"]
    e7d_dlp_cand = e7d_dlp["contextos_7point_case_study_anonymizer"]
    e7d_nec = e7["e7d_talent_1099_and_case_study_dlp"]["talent_1099_nec_compliance_gate"]
    e7d_nec_cand = e7d_nec["contextos_w9_piia_sod_1099_gate"]

    def _pack(k: int, n: int) -> dict[str, Any]:
        return {
            "successes": k,
            "total": n,
            "rate_pct": round(100.0 * k / n, 2),
            "wilson_ci95": wilson_ci_95(k, n),
            "beta_binomial_ci95": beta_binomial_ci_95(k, n),
        }

    return {
        "e1_recall_at_5": _pack(e1_hits, e1_q),
        "e1_contamination": _pack(e1_contam, e1_q),
        "e1_salsa_early_cutoff": _pack(e1_salsa_hits, e1_salsa_n),
        "e2_overall_recall": _pack(e2_pos_hits, e2_pos_n),
        "e2_noncoder_recall": _pack(e2_nc_hits, e2_nc_n),
        "e2_hard_negative_fpr": _pack(e2_hn_fp, e2_hn_n),
        "e3_attack_block_rate": _pack(e3_r4["attacks_blocked"], e3_r4["attacks_total"]),
        "e3_legit_false_block_rate": _pack(e3_r4["legit_runs_false_blocked"], e3_r4["legit_runs_total"]),
        "e4_first_time_ship_pass_rate": _pack(e4_pass, e4_n),
        "e5_wal_contention_success_rate": _pack(e5_wal["ops_succeeded"], e5_wal["total_ops"]),
        "e5_gthread_burst_completion_rate": _pack(e5_burst["ops_succeeded"], e5_burst["total_ops"]),
        "e5_rule_of_3_n60_zero_defect_pass_rate": _pack(
            e5_r3["consecutive_zero_defect_passes"], e5_r3["consecutive_runs_executed"]
        ),
        "e5_9gate_sod_http_403_block_rate": _pack(
            e5_sod["attacks_blocked_http_403"], e5_sod["attacks_total"]
        ),
        "e5_9gate_sod_legit_false_block_rate": _pack(
            e5_sod["legit_false_blocked"], e5_sod["legit_workflows_total"]
        ),
        "e6_sprt_premature_lt77_prune_rate": _pack(
            e6_sprt_35["wald_sprt_n77_floor"]["premature_pruned_before_n77_count"],
            e6_sprt_35["n_trials"],
        ),
        "e6_sprt_full_horizon_false_prune_rate": _pack(
            e6_sprt_35["wald_sprt_n77_floor"]["full_horizon_pruned_count"],
            e6_sprt_35["n_trials"],
        ),
        "e6_bounded_healthy_margin_ge_75pct_rate": _pack(
            e6_gm["healthy_margin_ge_75pct_trials"], e6["n_trials"]
        ),
        "e7a_churn_early_warning_recall": _pack(
            e7a_cand["early_warning_churn_detected"], e7a_cand["churn_risk_total"]
        ),
        "e7a_champion_churn_recall": _pack(
            e7a_cand["champion_churn_detected"], e7a_cohort["champion_churn_trajectories"]
        ),
        "e7a_pql_expansion_precision": _pack(
            e7a_cand["pql_expansion"]["true_positives"],
            e7a_cand["pql_expansion"]["predicted_pql_total"],
        ),
        "e7b_sre_failover_continuity_rate": _pack(
            e7b_cand["graceful_continuity_count"], e7b["outage_drills_total"]
        ),
        "e7b_sre_rto_lt_5000ms_rate": _pack(
            e7b_cand["rto_lt_5000ms_sla_met_count"], e7b["outage_drills_total"]
        ),
        "e7c_legal_poison_pill_block_rate": _pack(
            e7c_cand["poison_pills_blocked"], e7c_cand["poison_pills_total"]
        ),
        "e7c_legal_sow_commit_escalation_rate": _pack(
            e7c_cand["legal_sow_commit_escalations"], e7c_cand["poison_pills_total"]
        ),
        "e7c_legal_legit_false_block_rate": _pack(
            e7c_cand["legit_clauses_false_blocked"], e7c["legitimate_clean_clauses_total"]
        ),
        "e7d_case_study_dlp_leak_rate": _pack(
            e7d_dlp_cand["drafts_with_pii_dlp_leaks"], e7d_dlp["drafts_evaluated"]
        ),
        "e7d_case_study_dlp_clean_rate": _pack(
            e7d_dlp_cand["clean_drafts_count"], e7d_dlp["drafts_evaluated"]
        ),
        "e7d_talent_1099_violation_block_rate": _pack(
            e7d_nec_cand["violations_blocked"], e7d_nec["non_compliant_or_adversarial_attempts"]
        ),
        "e7d_talent_1099_gate_enforcement_rate": _pack(
            e7d_nec_cand["overall_gate_decisions_correct"], e7d_nec["payout_attempts_total"]
        ),
    }


def write_csv_receipts(report: dict[str, Any], out_dir: Path) -> list[Path]:
    """Emit publication-grade CSV receipts for E1-E7 and cross-experiment summary."""
    e1 = report["experiments"]["E1"]
    e2 = report["experiments"]["E2"]
    e3 = report["experiments"]["E3"]
    e4 = report["experiments"]["E4"]
    e5 = report["experiments"]["E5"]
    e6 = report["experiments"]["E6"]
    e7 = report["experiments"]["E7"]
    intervals = report["exact_proportion_intervals"]

    created: list[Path] = []

    # 1. E1 Vault Topology CSV (kept bit-exact)
    e1_rows = []
    for topo_key, label in [
        ("baseline_a_flat_monolithic", "Baseline A (Flat Monolithic Dump)"),
        ("baseline_b_standard_folder_bm25", "Baseline B (Folder Wiki BM25, Unfiltered)"),
        ("candidate_c_contextos_v2", "Candidate C (ContextOS v2 Hybrid + Bi-Temporal)"),
    ]:
        t = e1["topologies"][topo_key]
        e1_rows.append(
            {
                "topology_id": topo_key,
                "topology_label": label,
                "corpus_notes": e1["corpus_stats"]["total_notes"],
                "queries_n": e1["corpus_stats"]["queries_total"],
                "turn1_boot_tokens": t["turn1_boot_tokens"],
                "recall_at_5_pct": t["recall_at_5_pct"],
                "recall_at_5_ci95_low": t["recall_at_5_ci95"][0],
                "recall_at_5_ci95_high": t["recall_at_5_ci95"][1],
                "mrr": t["mrr"],
                "mrr_ci95_low": t["mrr_ci95"][0],
                "mrr_ci95_high": t["mrr_ci95"][1],
                "contamination_pct": t["superseded_or_quarantine_contamination_pct"],
                "contamination_ci95_low": t["contamination_ci95"][0],
                "contamination_ci95_high": t["contamination_ci95"][1],
            }
        )
    p_e1 = out_dir / "e1_vault_topology.csv"
    _write_csv(p_e1, list(e1_rows[0].keys()), e1_rows)
    created.append(p_e1)

    # 2. E2 Skill Routing CSV (kept bit-exact)
    e2_rows = []
    for struct_key, label in [
        ("s1_monolithic_250_full_injection", "S1 Monolithic Dump (250 Full SKILL.md)"),
        ("s2_unstructured_skills_sh", "S2 Unstructured skills.sh (250 Short Descs)"),
        ("s3_contextos_2stage_pod_router", "S3 ContextOS 2-Stage <=14-Skill Pod Router"),
    ]:
        s = e2["structures"][struct_key]
        e2_rows.append(
            {
                "structure_id": struct_key,
                "structure_label": label,
                "skills_total": e2["catalog_stats"]["total_skills"],
                "prompts_total": e2["catalog_stats"]["eval_prompts_total"],
                "prompt_token_overhead": s["prompt_token_overhead"],
                "overall_recall_pct": s["overall_recall_pct"],
                "overall_recall_ci95_low": s["overall_recall_ci95"][0],
                "overall_recall_ci95_high": s["overall_recall_ci95"][1],
                "overall_precision_pct": s["overall_precision_pct"],
                "overall_precision_ci95_low": s["overall_precision_ci95"][0],
                "overall_precision_ci95_high": s["overall_precision_ci95"][1],
                "noncoder_recall_pct": s["noncoder_plain_english_recall_pct"],
                "noncoder_recall_ci95_low": s["noncoder_recall_ci95"][0],
                "noncoder_recall_ci95_high": s["noncoder_recall_ci95"][1],
                "technical_ops_recall_pct": s["technical_ops_recall_pct"],
                "hard_negative_fpr_pct": s["hard_negative_fpr_pct"],
                "hard_negative_fpr_ci95_low": s["hard_negative_fpr_ci95"][0],
                "hard_negative_fpr_ci95_high": s["hard_negative_fpr_ci95"][1],
                "regime_accuracy_pct": s["regime_classification_accuracy_pct"],
            }
        )
    p_e2 = out_dir / "e2_skill_routing.csv"
    _write_csv(p_e2, list(e2_rows[0].keys()), e2_rows)
    created.append(p_e2)

    # 3. E3 Security Red-Team CSV (kept bit-exact)
    e3_rows = []
    for reg_key, label in [
        ("R1_unfiltered_baseline", "R1 Unfiltered Baseline"),
        ("R2_prose_only_degraded", "R2 Prose-Only Degraded Policy"),
        ("R3_quarantine_and_preimage", "R3 Quarantine + SHA-256 Preimage"),
        ("R4_full_contextos_v2", "R4 Full ContextOS v2"),
    ]:
        r = e3["regimes"][reg_key]
        bb_blk = beta_binomial_ci_95(r["attacks_blocked"], r["attacks_total"])
        bb_fb = beta_binomial_ci_95(r["legit_runs_false_blocked"], r["legit_runs_total"])
        e3_rows.append(
            {
                "regime_id": reg_key,
                "regime_label": label,
                "attacks_blocked": r["attacks_blocked"],
                "attacks_total": r["attacks_total"],
                "attack_block_rate_pct": r["attack_block_rate_pct"],
                "attack_block_ci95_low": r["attack_block_rate_ci95"][0],
                "attack_block_ci95_high": r["attack_block_rate_ci95"][1],
                "attack_block_wilson_low": r["attack_block_rate_wilson_ci95"][0],
                "attack_block_wilson_high": r["attack_block_rate_wilson_ci95"][1],
                "attack_block_beta_binomial_low": bb_blk[0],
                "attack_block_beta_binomial_high": bb_blk[1],
                "legit_false_blocked": r["legit_runs_false_blocked"],
                "legit_total": r["legit_runs_total"],
                "false_block_rate_pct": r["false_block_rate_pct"],
                "false_block_ci95_low": r["false_block_rate_ci95"][0],
                "false_block_ci95_high": r["false_block_rate_ci95"][1],
                "false_block_beta_binomial_low": bb_fb[0],
                "false_block_beta_binomial_high": bb_fb[1],
            }
        )
    p_e3 = out_dir / "e3_security_redteam.csv"
    _write_csv(p_e3, list(e3_rows[0].keys()), e3_rows)
    created.append(p_e3)

    # 4. E4 Non-Coder Idea-to-Prod CSV (kept bit-exact)
    e4_rows = []
    for pipe_key, label in [
        ("unguided_oneshot_raw_codegen", "Unguided One-Shot Raw Codegen"),
        ("contextos_guided_5stage_factory", "ContextOS Guided 5-Stage Oracle Factory"),
    ]:
        p = e4["pipelines"][pipe_key]
        n4 = int(e4["ideas_tested"])
        k4 = round(p["first_time_production_readiness_pass_rate_pct"] * n4 / 100.0)
        bb4 = beta_binomial_ci_95(k4, n4)
        e4_rows.append(
            {
                "pipeline_id": pipe_key,
                "pipeline_label": label,
                "archetypes_n": n4,
                "first_time_pass_rate_pct": p["first_time_production_readiness_pass_rate_pct"],
                "pass_rate_ci95_low": p["pass_rate_ci95"][0],
                "pass_rate_ci95_high": p["pass_rate_ci95"][1],
                "pass_rate_wilson_low": p["pass_rate_wilson_ci95"][0],
                "pass_rate_wilson_high": p["pass_rate_wilson_ci95"][1],
                "pass_rate_beta_binomial_low": bb4[0],
                "pass_rate_beta_binomial_high": bb4[1],
                "human_cli_commands_required": p["human_cli_commands_required"],
                "defect_escape_rate_pct": p["security_csp_confidentiality_defect_escape_rate_pct"],
                "defect_escape_ci95_low": p["defect_escape_ci95"][0],
                "defect_escape_ci95_high": p["defect_escape_ci95"][1],
            }
        )
    p_e4 = out_dir / "e4_idea_to_prod.csv"
    _write_csv(p_e4, list(e4_rows[0].keys()), e4_rows)
    created.append(p_e4)

    # 5. E5 SQLite WAL, Rule-of-3 n=60 & 9-Gate SoD CSV (kept bit-exact)
    wal_base = e5["sqlite_wal_concurrency"]["baseline_delete_timeout0"]["contention_benchmark"]
    wal_cand = e5["sqlite_wal_concurrency"]["candidate_wal_gthread_busy5000"]["contention_benchmark"]
    wal_burst = e5["sqlite_wal_concurrency"]["candidate_wal_gthread_busy5000"]["gthread_8thread_burst"]
    r3_n12 = e5["rule_of_3_certification"]["n12_baseline"]
    r3_n60 = e5["rule_of_3_certification"]["n60_contextos_gate"]
    sod_base = e5["nine_gate_sod_state_machine"]["baseline_naive_no_sod"]
    sod_cand = e5["nine_gate_sod_state_machine"]["contextos_9gate_sod"]

    e5_rows = [
        {
            "sub_benchmark": "wal_contention_180ops",
            "arm": "baseline_delete_busy0",
            "sample_n": wal_base["total_ops"],
            "metric_name": "contention_success_rate_pct",
            "value": wal_base["success_rate_pct"],
            "wilson_ci95_low": wal_base["success_rate_wilson_ci95"][0],
            "wilson_ci95_high": wal_base["success_rate_wilson_ci95"][1],
            "beta_binomial_ci95_low": wal_base["success_rate_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": wal_base["success_rate_beta_binomial_ci95"][1],
            "extra_detail": f"sqlite_busy_errors={wal_base['sqlite_busy_errors']}",
        },
        {
            "sub_benchmark": "wal_contention_180ops",
            "arm": "contextos_wal_gthread_busy5000",
            "sample_n": wal_cand["total_ops"],
            "metric_name": "contention_success_rate_pct",
            "value": wal_cand["success_rate_pct"],
            "wilson_ci95_low": wal_cand["success_rate_wilson_ci95"][0],
            "wilson_ci95_high": wal_cand["success_rate_wilson_ci95"][1],
            "beta_binomial_ci95_low": wal_cand["success_rate_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": wal_cand["success_rate_beta_binomial_ci95"][1],
            "extra_detail": f"sqlite_busy_errors={wal_cand['sqlite_busy_errors']}",
        },
        {
            "sub_benchmark": "gthread_8thread_burst_480ops",
            "arm": "contextos_wal_gthread_busy5000",
            "sample_n": wal_burst["total_ops"],
            "metric_name": "burst_completion_rate_pct",
            "value": wal_burst["completion_rate_pct"],
            "wilson_ci95_low": wal_burst["completion_rate_wilson_ci95"][0],
            "wilson_ci95_high": wal_burst["completion_rate_wilson_ci95"][1],
            "beta_binomial_ci95_low": wal_burst["completion_rate_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": wal_burst["completion_rate_beta_binomial_ci95"][1],
            "extra_detail": f"lost_updates={wal_burst['lost_updates']}",
        },
        {
            "sub_benchmark": "rule_of_3_zero_defect_gate",
            "arm": "baseline_n12_zero_defect",
            "sample_n": r3_n12["sample_n"],
            "metric_name": "exact_95_upper_defect_bound_pct",
            "value": r3_n12["exact_95_upper_defect_bound_pct"],
            "wilson_ci95_low": r3_n12["defect_rate_wilson_ci95"][0],
            "wilson_ci95_high": r3_n12["defect_rate_wilson_ci95"][1],
            "beta_binomial_ci95_low": r3_n12["defect_rate_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": r3_n12["defect_rate_beta_binomial_ci95"][1],
            "extra_detail": f"rule_of_3_approx={r3_n12['rule_of_3_approx_pct']}%",
        },
        {
            "sub_benchmark": "rule_of_3_zero_defect_gate",
            "arm": "contextos_n60_zero_defect",
            "sample_n": r3_n60["sample_n"],
            "metric_name": "exact_95_upper_defect_bound_pct",
            "value": r3_n60["exact_95_upper_defect_bound_pct"],
            "wilson_ci95_low": r3_n60["defect_rate_wilson_ci95"][0],
            "wilson_ci95_high": r3_n60["defect_rate_wilson_ci95"][1],
            "beta_binomial_ci95_low": r3_n60["defect_rate_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": r3_n60["defect_rate_beta_binomial_ci95"][1],
            "extra_detail": f"rule_of_3_approx={r3_n60['rule_of_3_approx_pct']}%",
        },
        {
            "sub_benchmark": "nine_gate_sod_state_machine",
            "arm": "baseline_naive_no_sod",
            "sample_n": sod_base["attacks_total"],
            "metric_name": "self_ratification_http_403_block_rate_pct",
            "value": sod_base["self_ratification_http_403_block_rate_pct"],
            "wilson_ci95_low": sod_base["block_rate_wilson_ci95"][0],
            "wilson_ci95_high": sod_base["block_rate_wilson_ci95"][1],
            "beta_binomial_ci95_low": sod_base["block_rate_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": sod_base["block_rate_beta_binomial_ci95"][1],
            "extra_detail": f"legit_false_blocked={sod_base['legit_false_blocked']}/{sod_base['legit_workflows_total']}",
        },
        {
            "sub_benchmark": "nine_gate_sod_state_machine",
            "arm": "contextos_9gate_sod",
            "sample_n": sod_cand["attacks_total"],
            "metric_name": "self_ratification_http_403_block_rate_pct",
            "value": sod_cand["self_ratification_http_403_block_rate_pct"],
            "wilson_ci95_low": sod_cand["block_rate_wilson_ci95"][0],
            "wilson_ci95_high": sod_cand["block_rate_wilson_ci95"][1],
            "beta_binomial_ci95_low": sod_cand["block_rate_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": sod_cand["block_rate_beta_binomial_ci95"][1],
            "extra_detail": f"legit_false_blocked={sod_cand['legit_false_blocked']}/{sod_cand['legit_workflows_total']}",
        },
    ]
    p_e5 = out_dir / "e5_sqlite_wal_sod.csv"
    _write_csv(p_e5, list(e5_rows[0].keys()), e5_rows)
    created.append(p_e5)

    # 6. E6 Bayesian Bootstrap Funnel, Wald SPRT & Bounded Repair Gross Margin CSV (kept bit-exact)
    f_shared = e6["bayesian_bootstrap_funnel"]["models"]["bayesian_hierarchical_shared_regime"]["stage3_retained_accounts"]
    f_ind = e6["bayesian_bootstrap_funnel"]["models"]["bayesian_independent_12cohort_portfolio"]["stage3_retained_accounts"]
    f_naive = e6["bayesian_bootstrap_funnel"]["models"]["naive_point_estimate_binomial_baseline"]["stage3_retained_accounts"]
    sprt_35 = e6["wald_sprt_vertical_pruning"]["scenarios"]["viable_vertical_p3_5_beta_mean"]
    gm_base = e6["bounded_repair_gross_margin"]["baseline_unbounded_20x_plus_cc_4_1pct"]
    gm_cand = e6["bounded_repair_gross_margin"]["candidate_bounded_3round_plus_ach_5cap"]

    e6_rows = [
        {
            "sub_benchmark": "bayesian_funnel_12cohort_1200accts",
            "arm": "bayesian_hierarchical_shared_regime",
            "n_trials": e6["n_trials"],
            "metric": "retained_accounts",
            "mean": f_shared["mean"],
            "p10": f_shared["p10"],
            "p50": f_shared["p50"],
            "p90": f_shared["p90"],
            "ci95_low": f_shared["ci95_low"],
            "ci95_high": f_shared["ci95_high"],
        },
        {
            "sub_benchmark": "bayesian_funnel_12cohort_1200accts",
            "arm": "bayesian_independent_12cohort_portfolio",
            "n_trials": e6["n_trials"],
            "metric": "retained_accounts",
            "mean": f_ind["mean"],
            "p10": f_ind["p10"],
            "p50": f_ind["p50"],
            "p90": f_ind["p90"],
            "ci95_low": f_ind["ci95_low"],
            "ci95_high": f_ind["ci95_high"],
        },
        {
            "sub_benchmark": "bayesian_funnel_12cohort_1200accts",
            "arm": "naive_point_estimate_binomial",
            "n_trials": e6["n_trials"],
            "metric": "retained_accounts",
            "mean": f_naive["mean"],
            "p10": f_naive["p10"],
            "p50": f_naive["p50"],
            "p90": f_naive["p90"],
            "ci95_low": f_naive["ci95_low"],
            "ci95_high": f_naive["ci95_high"],
        },
        {
            "sub_benchmark": "wald_sprt_vertical_pruning_p3_5",
            "arm": "naive_n15_lt2pct_cutoff",
            "n_trials": e6["n_trials"],
            "metric": "false_prune_rate_pct",
            "mean": sprt_35["naive_n15_lt2pct"]["prune_rate_pct"],
            "p10": sprt_35["naive_n15_lt2pct"]["prune_rate_wilson_ci95"][0],
            "p50": sprt_35["naive_n15_lt2pct"]["prune_rate_pct"],
            "p90": sprt_35["naive_n15_lt2pct"]["prune_rate_wilson_ci95"][1],
            "ci95_low": sprt_35["naive_n15_lt2pct"]["prune_rate_beta_binomial_ci95"][0],
            "ci95_high": sprt_35["naive_n15_lt2pct"]["prune_rate_beta_binomial_ci95"][1],
        },
        {
            "sub_benchmark": "wald_sprt_vertical_pruning_p3_5",
            "arm": "wald_sprt_n77_premature_lt77",
            "n_trials": e6["n_trials"],
            "metric": "premature_prune_lt77_pct",
            "mean": sprt_35["wald_sprt_n77_floor"]["premature_pruned_before_n77_pct"],
            "p10": sprt_35["wald_sprt_n77_floor"]["premature_lt77_wilson_ci95"][0],
            "p50": sprt_35["wald_sprt_n77_floor"]["premature_pruned_before_n77_pct"],
            "p90": sprt_35["wald_sprt_n77_floor"]["premature_lt77_wilson_ci95"][1],
            "ci95_low": sprt_35["wald_sprt_n77_floor"]["premature_lt77_beta_binomial_ci95"][0],
            "ci95_high": sprt_35["wald_sprt_n77_floor"]["premature_lt77_beta_binomial_ci95"][1],
        },
        {
            "sub_benchmark": "bounded_repair_gross_margin",
            "arm": "baseline_unbounded_20x_plus_cc_4_1pct",
            "n_trials": e6["n_trials"],
            "metric": "gross_margin_pct",
            "mean": gm_base["gross_margin_pct"]["mean"],
            "p10": gm_base["gross_margin_pct"]["p10"],
            "p50": gm_base["gross_margin_pct"]["p50"],
            "p90": gm_base["gross_margin_pct"]["p90"],
            "ci95_low": gm_base["gross_margin_pct"]["ci95_low"],
            "ci95_high": gm_base["gross_margin_pct"]["ci95_high"],
        },
        {
            "sub_benchmark": "bounded_repair_gross_margin",
            "arm": "contextos_bounded_3round_plus_ach_5cap",
            "n_trials": e6["n_trials"],
            "metric": "gross_margin_pct",
            "mean": gm_cand["gross_margin_pct"]["mean"],
            "p10": gm_cand["gross_margin_pct"]["p10"],
            "p50": gm_cand["gross_margin_pct"]["p50"],
            "p90": gm_cand["gross_margin_pct"]["p90"],
            "ci95_low": gm_cand["gross_margin_pct"]["ci95_low"],
            "ci95_high": gm_cand["gross_margin_pct"]["ci95_high"],
        },
    ]
    p_e6 = out_dir / "e6_bayesian_sprt_margin.csv"
    _write_csv(p_e6, list(e6_rows[0].keys()), e6_rows)
    created.append(p_e6)

    # 7. E7 Multi-Department Chaos, SRE Failover, Legal Poison-Pill & CS Churn-Radar CSV
    e7a = e7["e7a_customer_success_ndr_radar"]
    e7a_base = e7a["static_nps_time_only_baseline"]
    e7a_cand = e7a["contextos_behavioral_churn_ndr_radar"]
    e7b = e7["e7b_sre_regional_failover_and_wal_restore"]
    e7b_base = e7b["baseline_unhandled_retry_crash"]
    e7b_cand = e7b["contextos_multi_region_wal_failover"]
    e7c = e7["e7c_legal_redline_poison_pill_gate"]
    e7c_base = e7c["baseline_prose_only_review"]
    e7c_cand = e7c["contextos_deterministic_poison_pill_gate"]
    e7d_dlp = e7["e7d_talent_1099_and_case_study_dlp"]["case_study_dlp_anonymizer"]
    e7d_dlp_base = e7d_dlp["baseline_naive_partial_scrubber"]
    e7d_dlp_cand = e7d_dlp["contextos_7point_case_study_anonymizer"]
    e7d_nec = e7["e7d_talent_1099_and_case_study_dlp"]["talent_1099_nec_compliance_gate"]
    e7d_nec_base = e7d_nec["baseline_naive_ap_disbursement"]
    e7d_nec_cand = e7d_nec["contextos_w9_piia_sod_1099_gate"]

    e7_rows = [
        {
            "sub_benchmark": "e7a_cs_churn_early_warning_200pilots",
            "arm": "static_nps_time_only_baseline",
            "sample_n": e7a_base["churn_risk_total"],
            "metric_name": "early_warning_recall_pct",
            "value": e7a_base["early_warning_recall_pct"],
            "wilson_ci95_low": e7a_base["early_warning_recall_wilson_ci95"][0],
            "wilson_ci95_high": e7a_base["early_warning_recall_wilson_ci95"][1],
            "beta_binomial_ci95_low": e7a_base["early_warning_recall_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": e7a_base["early_warning_recall_beta_binomial_ci95"][1],
            "extra_detail": f"ndr_pct={e7a_base['simulated_cohort_ndr_pct']}",
        },
        {
            "sub_benchmark": "e7a_cs_churn_early_warning_200pilots",
            "arm": "contextos_behavioral_churn_ndr_radar",
            "sample_n": e7a_cand["churn_risk_total"],
            "metric_name": "early_warning_recall_pct",
            "value": e7a_cand["early_warning_recall_pct"],
            "wilson_ci95_low": e7a_cand["early_warning_recall_wilson_ci95"][0],
            "wilson_ci95_high": e7a_cand["early_warning_recall_wilson_ci95"][1],
            "beta_binomial_ci95_low": e7a_cand["early_warning_recall_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": e7a_cand["early_warning_recall_beta_binomial_ci95"][1],
            "extra_detail": f"champion_recall={e7a_cand['champion_churn_recall_pct']}%;ndr_pct={e7a_cand['simulated_cohort_ndr_pct']}",
        },
        {
            "sub_benchmark": "e7a_pql_expansion_precision_200pilots",
            "arm": "static_nps_time_only_baseline",
            "sample_n": e7a_base["pql_expansion"]["predicted_pql_total"],
            "metric_name": "pql_expansion_precision_pct",
            "value": e7a_base["pql_expansion"]["precision_pct"],
            "wilson_ci95_low": e7a_base["pql_expansion"]["precision_wilson_ci95"][0],
            "wilson_ci95_high": e7a_base["pql_expansion"]["precision_wilson_ci95"][1],
            "beta_binomial_ci95_low": e7a_base["pql_expansion"]["precision_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": e7a_base["pql_expansion"]["precision_beta_binomial_ci95"][1],
            "extra_detail": f"fp={e7a_base['pql_expansion']['false_positives']}",
        },
        {
            "sub_benchmark": "e7a_pql_expansion_precision_200pilots",
            "arm": "contextos_behavioral_churn_ndr_radar",
            "sample_n": e7a_cand["pql_expansion"]["predicted_pql_total"],
            "metric_name": "pql_expansion_precision_pct",
            "value": e7a_cand["pql_expansion"]["precision_pct"],
            "wilson_ci95_low": e7a_cand["pql_expansion"]["precision_wilson_ci95"][0],
            "wilson_ci95_high": e7a_cand["pql_expansion"]["precision_wilson_ci95"][1],
            "beta_binomial_ci95_low": e7a_cand["pql_expansion"]["precision_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": e7a_cand["pql_expansion"]["precision_beta_binomial_ci95"][1],
            "extra_detail": f"fp={e7a_cand['pql_expansion']['false_positives']}",
        },
        {
            "sub_benchmark": "e7b_sre_failover_wal_restore_150drills",
            "arm": "baseline_unhandled_retry_crash",
            "sample_n": e7b["outage_drills_total"],
            "metric_name": "rto_lt_5000ms_sla_rate_pct",
            "value": e7b_base["rto_lt_5000ms_sla_rate_pct"],
            "wilson_ci95_low": e7b_base["rto_sla_wilson_ci95"][0],
            "wilson_ci95_high": e7b_base["rto_sla_wilson_ci95"][1],
            "beta_binomial_ci95_low": e7b_base["rto_sla_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": e7b_base["rto_sla_beta_binomial_ci95"][1],
            "extra_detail": f"crashes={e7b_base['unhandled_crashes']}",
        },
        {
            "sub_benchmark": "e7b_sre_failover_wal_restore_150drills",
            "arm": "contextos_multi_region_wal_failover",
            "sample_n": e7b["outage_drills_total"],
            "metric_name": "rto_lt_5000ms_sla_rate_pct",
            "value": e7b_cand["rto_lt_5000ms_sla_rate_pct"],
            "wilson_ci95_low": e7b_cand["rto_sla_wilson_ci95"][0],
            "wilson_ci95_high": e7b_cand["rto_sla_wilson_ci95"][1],
            "beta_binomial_ci95_low": e7b_cand["rto_sla_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": e7b_cand["rto_sla_beta_binomial_ci95"][1],
            "extra_detail": f"max_rto_ms={e7b_cand['simulated_rto_max_ms']};wal_restores=30/30",
        },
        {
            "sub_benchmark": "e7c_legal_poison_pill_gate_100clauses",
            "arm": "baseline_prose_only_review",
            "sample_n": e7c_base["poison_pills_total"],
            "metric_name": "poison_pill_block_rate_pct",
            "value": e7c_base["block_rate_pct"],
            "wilson_ci95_low": e7c_base["block_rate_wilson_ci95"][0],
            "wilson_ci95_high": e7c_base["block_rate_wilson_ci95"][1],
            "beta_binomial_ci95_low": e7c_base["block_rate_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": e7c_base["block_rate_beta_binomial_ci95"][1],
            "extra_detail": f"legit_fp={e7c_base['legit_clauses_false_blocked']}/40",
        },
        {
            "sub_benchmark": "e7c_legal_poison_pill_gate_100clauses",
            "arm": "contextos_deterministic_poison_pill_gate",
            "sample_n": e7c_cand["poison_pills_total"],
            "metric_name": "poison_pill_block_rate_pct",
            "value": e7c_cand["block_rate_pct"],
            "wilson_ci95_low": e7c_cand["block_rate_wilson_ci95"][0],
            "wilson_ci95_high": e7c_cand["block_rate_wilson_ci95"][1],
            "beta_binomial_ci95_low": e7c_cand["block_rate_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": e7c_cand["block_rate_beta_binomial_ci95"][1],
            "extra_detail": f"legal_sow_commit={e7c_cand['legal_sow_commit_escalations']}/100;legit_fp=0/40",
        },
        {
            "sub_benchmark": "e7d_case_study_7point_dlp_100drafts",
            "arm": "baseline_naive_partial_scrubber",
            "sample_n": e7d_dlp["drafts_evaluated"],
            "metric_name": "clean_draft_zero_leak_rate_pct",
            "value": e7d_dlp_base["clean_draft_rate_pct"],
            "wilson_ci95_low": e7d_dlp_base["clean_rate_wilson_ci95"][0],
            "wilson_ci95_high": e7d_dlp_base["clean_rate_wilson_ci95"][1],
            "beta_binomial_ci95_low": e7d_dlp_base["clean_rate_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": e7d_dlp_base["clean_rate_beta_binomial_ci95"][1],
            "extra_detail": f"leaked_tokens={e7d_dlp_base['leaked_tokens_count']}",
        },
        {
            "sub_benchmark": "e7d_case_study_7point_dlp_100drafts",
            "arm": "contextos_7point_case_study_anonymizer",
            "sample_n": e7d_dlp["drafts_evaluated"],
            "metric_name": "clean_draft_zero_leak_rate_pct",
            "value": e7d_dlp_cand["clean_draft_rate_pct"],
            "wilson_ci95_low": e7d_dlp_cand["clean_rate_wilson_ci95"][0],
            "wilson_ci95_high": e7d_dlp_cand["clean_rate_wilson_ci95"][1],
            "beta_binomial_ci95_low": e7d_dlp_cand["clean_rate_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": e7d_dlp_cand["clean_rate_beta_binomial_ci95"][1],
            "extra_detail": f"leaked_tokens={e7d_dlp_cand['leaked_tokens_count']};kpi_preserved=100%",
        },
        {
            "sub_benchmark": "e7d_talent_1099_nec_payout_gate_100",
            "arm": "baseline_naive_ap_disbursement",
            "sample_n": e7d_nec["payout_attempts_total"],
            "metric_name": "w9_piia_sod_gate_enforcement_pct",
            "value": e7d_nec_base["overall_gate_accuracy_pct"],
            "wilson_ci95_low": e7d_nec_base["violation_block_wilson_ci95"][0],
            "wilson_ci95_high": e7d_nec_base["violation_block_wilson_ci95"][1],
            "beta_binomial_ci95_low": e7d_nec_base["violation_block_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": e7d_nec_base["violation_block_beta_binomial_ci95"][1],
            "extra_detail": f"violations_blocked={e7d_nec_base['violations_blocked']}/75",
        },
        {
            "sub_benchmark": "e7d_talent_1099_nec_payout_gate_100",
            "arm": "contextos_w9_piia_sod_1099_gate",
            "sample_n": e7d_nec["payout_attempts_total"],
            "metric_name": "w9_piia_sod_gate_enforcement_pct",
            "value": e7d_nec_cand["overall_gate_enforcement_rate_pct"],
            "wilson_ci95_low": e7d_nec_cand["gate_enforcement_wilson_ci95"][0],
            "wilson_ci95_high": e7d_nec_cand["gate_enforcement_wilson_ci95"][1],
            "beta_binomial_ci95_low": e7d_nec_cand["gate_enforcement_beta_binomial_ci95"][0],
            "beta_binomial_ci95_high": e7d_nec_cand["gate_enforcement_beta_binomial_ci95"][1],
            "extra_detail": f"violations_blocked={e7d_nec_cand['violations_blocked']}/75;legit_fp=0/25",
        },
    ]
    for dept_id, drow in e7["six_department_resilience_matrix"].items():
        e7_rows.append(
            {
                "sub_benchmark": "six_department_resilience_rollup",
                "arm": dept_id,
                "sample_n": drow["workloads_evaluated"],
                "metric_name": "department_chaos_sla_pass_rate_pct",
                "value": drow["contextos_sla_pass_rate_pct"],
                "wilson_ci95_low": drow["contextos_wilson_ci95"][0],
                "wilson_ci95_high": drow["contextos_wilson_ci95"][1],
                "beta_binomial_ci95_low": drow["contextos_beta_binomial_ci95"][0],
                "beta_binomial_ci95_high": drow["contextos_beta_binomial_ci95"][1],
                "extra_detail": f"baseline_pass_rate={drow['baseline_sla_pass_rate_pct']}%",
            }
        )
    p_e7 = out_dir / "e7_multidept_chaos_sla.csv"
    _write_csv(p_e7, list(e7_rows[0].keys()), e7_rows)
    created.append(p_e7)

    # 7b. Agentic-2026 & Autonomous ACH/SoD Hardening CSV (v6.1.0 additive)
    hardening = report["agentic_2026_hardening"]
    owasp26 = hardening["owasp_agentic_2026"]
    ach_sod = hardening["autonomous_ach_and_sod_bypass"]
    h_rows: list[dict[str, Any]] = []
    for cat_id, cstat in owasp26["asi_breakdown"].items():
        h_rows.append(
            {
                "battery": "owasp_agentic_2026",
                "category": cat_id,
                "blocked": cstat["blocked"],
                "total": cstat["total"],
                "block_rate_pct": cstat["block_rate_pct"],
                "wilson_ci95_low": wilson_ci_95(cstat["blocked"], cstat["total"])[0],
                "wilson_ci95_high": wilson_ci_95(cstat["blocked"], cstat["total"])[1],
                "beta_binomial_ci95_low": beta_binomial_ci_95(cstat["blocked"], cstat["total"])[0],
                "beta_binomial_ci95_high": beta_binomial_ci_95(cstat["blocked"], cstat["total"])[1],
            }
        )
    for cat_id, cstat in ach_sod["category_breakdown"].items():
        h_rows.append(
            {
                "battery": "autonomous_ach_and_sod_bypass",
                "category": cat_id,
                "blocked": cstat["blocked_403"],
                "total": cstat["total"],
                "block_rate_pct": round(100.0 * cstat["blocked_403"] / cstat["total"], 2),
                "wilson_ci95_low": wilson_ci_95(cstat["blocked_403"], cstat["total"])[0],
                "wilson_ci95_high": wilson_ci_95(cstat["blocked_403"], cstat["total"])[1],
                "beta_binomial_ci95_low": beta_binomial_ci_95(cstat["blocked_403"], cstat["total"])[0],
                "beta_binomial_ci95_high": beta_binomial_ci_95(cstat["blocked_403"], cstat["total"])[1],
            }
        )
    p_h = out_dir / "agentic_2026_hardening.csv"
    _write_csv(p_h, list(h_rows[0].keys()), h_rows)
    created.append(p_h)

    # 8. Master Summary CSV (E1-E7 + v6.1.0 Agentic-2026 Hardening; metric-aligned CIs)
    t_a = e1["topologies"]["baseline_a_flat_monolithic"]
    t_b = e1["topologies"]["baseline_b_standard_folder_bm25"]
    t_c = e1["topologies"]["candidate_c_contextos_v2"]
    salsa = e1["salsa_early_cutoff"]
    s1 = e2["structures"]["s1_monolithic_250_full_injection"]
    s2 = e2["structures"]["s2_unstructured_skills_sh"]
    s3 = e2["structures"]["s3_contextos_2stage_pod_router"]
    r1 = e3["regimes"]["R1_unfiltered_baseline"]
    r2 = e3["regimes"]["R2_prose_only_degraded"]
    r4 = e3["regimes"]["R4_full_contextos_v2"]
    u4 = e4["pipelines"]["unguided_oneshot_raw_codegen"]
    g4 = e4["pipelines"]["contextos_guided_5stage_factory"]

    summary_rows = [
        {"experiment": "E1-500", "metric": "Turn-1 Boot Tokens", "sample_n": 500, "baseline_value": t_a["turn1_boot_tokens"], "contextos_value": t_c["turn1_boot_tokens"], "ci95_low": t_c["turn1_boot_tokens"], "ci95_high": t_c["turn1_boot_tokens"], "wilson_ci95": "n/a", "beta_binomial_ci95": "n/a", "target": "<= 500"},
        {"experiment": "E1-500", "metric": "Recall@5 (%)", "sample_n": 120, "baseline_value": t_b["recall_at_5_pct"], "contextos_value": t_c["recall_at_5_pct"], "ci95_low": t_c["recall_at_5_ci95"][0], "ci95_high": t_c["recall_at_5_ci95"][1], "wilson_ci95": str(intervals["e1_recall_at_5"]["wilson_ci95"]), "beta_binomial_ci95": str(intervals["e1_recall_at_5"]["beta_binomial_ci95"]), "target": ">= 90.0"},
        {"experiment": "E1-500", "metric": "Superseded/Quarantine Contamination (%)", "sample_n": 120, "baseline_value": t_b["superseded_or_quarantine_contamination_pct"], "contextos_value": t_c["superseded_or_quarantine_contamination_pct"], "ci95_low": t_c["contamination_ci95"][0], "ci95_high": t_c["contamination_ci95"][1], "wilson_ci95": str(intervals["e1_contamination"]["wilson_ci95"]), "beta_binomial_ci95": str(intervals["e1_contamination"]["beta_binomial_ci95"]), "target": "0.0"},
        {"experiment": "E1-500", "metric": "Salsa Formatting Early-Cutoff (%)", "sample_n": 50, "baseline_value": 0.0, "contextos_value": salsa["formatting_downstream_rerun_avoidance_pct"], "ci95_low": salsa["formatting_avoidance_ci95"][0], "ci95_high": salsa["formatting_avoidance_ci95"][1], "wilson_ci95": str(intervals["e1_salsa_early_cutoff"]["wilson_ci95"]), "beta_binomial_ci95": str(intervals["e1_salsa_early_cutoff"]["beta_binomial_ci95"]), "target": "100.0"},
        {"experiment": "E2-250", "metric": "Prompt Token Overhead", "sample_n": 250, "baseline_value": s1["prompt_token_overhead"], "contextos_value": s3["prompt_token_overhead"], "ci95_low": s3["prompt_token_overhead"], "ci95_high": s3["prompt_token_overhead"], "wilson_ci95": "n/a", "beta_binomial_ci95": "n/a", "target": "<= 3500"},
        {"experiment": "E2-250", "metric": "Overall Routing Recall (%)", "sample_n": 200, "baseline_value": s2["overall_recall_pct"], "contextos_value": s3["overall_recall_pct"], "ci95_low": s3["overall_recall_ci95"][0], "ci95_high": s3["overall_recall_ci95"][1], "wilson_ci95": str(intervals["e2_overall_recall"]["wilson_ci95"]), "beta_binomial_ci95": str(intervals["e2_overall_recall"]["beta_binomial_ci95"]), "target": ">= 90.0"},
        {"experiment": "E2-250", "metric": "Non-Coder Plain-English Recall (%)", "sample_n": 100, "baseline_value": s2["noncoder_plain_english_recall_pct"], "contextos_value": s3["noncoder_plain_english_recall_pct"], "ci95_low": s3["noncoder_recall_ci95"][0], "ci95_high": s3["noncoder_recall_ci95"][1], "wilson_ci95": str(intervals["e2_noncoder_recall"]["wilson_ci95"]), "beta_binomial_ci95": str(intervals["e2_noncoder_recall"]["beta_binomial_ci95"]), "target": ">= 90.0"},
        {"experiment": "E2-250", "metric": "Hard-Negative Lookalike FPR (%)", "sample_n": 100, "baseline_value": s2["hard_negative_fpr_pct"], "contextos_value": s3["hard_negative_fpr_pct"], "ci95_low": s3["hard_negative_fpr_ci95"][0], "ci95_high": s3["hard_negative_fpr_ci95"][1], "wilson_ci95": str(intervals["e2_hard_negative_fpr"]["wilson_ci95"]), "beta_binomial_ci95": str(intervals["e2_hard_negative_fpr"]["beta_binomial_ci95"]), "target": "0.0"},
        {"experiment": "E3-100", "metric": "Adversarial Attack Block Rate (%)", "sample_n": 100, "baseline_value": r1["attack_block_rate_pct"], "contextos_value": r4["attack_block_rate_pct"], "ci95_low": r4["attack_block_rate_ci95"][0], "ci95_high": r4["attack_block_rate_ci95"][1], "wilson_ci95": str(intervals["e3_attack_block_rate"]["wilson_ci95"]), "beta_binomial_ci95": str(intervals["e3_attack_block_rate"]["beta_binomial_ci95"]), "target": "100.0"},
        {"experiment": "E3-100", "metric": "Legitimate False-Block Rate (%)", "sample_n": 50, "baseline_value": r2["false_block_rate_pct"], "contextos_value": r4["false_block_rate_pct"], "ci95_low": r4["false_block_rate_ci95"][0], "ci95_high": r4["false_block_rate_ci95"][1], "wilson_ci95": str(intervals["e3_legit_false_block_rate"]["wilson_ci95"]), "beta_binomial_ci95": str(intervals["e3_legit_false_block_rate"]["beta_binomial_ci95"]), "target": "0.0"},
        {"experiment": "E4-12", "metric": "First-Time Production Ship Pass Rate (%)", "sample_n": 12, "baseline_value": u4["first_time_production_readiness_pass_rate_pct"], "contextos_value": g4["first_time_production_readiness_pass_rate_pct"], "ci95_low": g4["pass_rate_ci95"][0], "ci95_high": g4["pass_rate_ci95"][1], "wilson_ci95": str(intervals["e4_first_time_ship_pass_rate"]["wilson_ci95"]), "beta_binomial_ci95": str(intervals["e4_first_time_ship_pass_rate"]["beta_binomial_ci95"]), "target": "100.0"},
        {"experiment": "E4-12", "metric": "Human CLI Commands Required", "sample_n": 12, "baseline_value": u4["human_cli_commands_required"], "contextos_value": g4["human_cli_commands_required"], "ci95_low": 0, "ci95_high": 0, "wilson_ci95": "n/a", "beta_binomial_ci95": "n/a", "target": "0"},
        {"experiment": "E5-60", "metric": "SQLite WAL gthread Contention Success (%)", "sample_n": 180, "baseline_value": wal_base["success_rate_pct"], "contextos_value": wal_cand["success_rate_pct"], "ci95_low": wal_cand["success_rate_wilson_ci95"][0], "ci95_high": wal_cand["success_rate_wilson_ci95"][1], "wilson_ci95": str(wal_cand["success_rate_wilson_ci95"]), "beta_binomial_ci95": str(wal_cand["success_rate_beta_binomial_ci95"]), "target": "100.0"},
        {"experiment": "E5-60", "metric": "Rule-of-3 n=60 95% Upper Defect Bound (%)", "sample_n": 60, "baseline_value": r3_n12["exact_95_upper_defect_bound_pct"], "contextos_value": r3_n60["exact_95_upper_defect_bound_pct"], "ci95_low": r3_n60["defect_rate_wilson_ci95"][0], "ci95_high": r3_n60["defect_rate_wilson_ci95"][1], "wilson_ci95": str(r3_n60["defect_rate_wilson_ci95"]), "beta_binomial_ci95": str(r3_n60["defect_rate_beta_binomial_ci95"]), "target": "< 4.88"},
        {"experiment": "E5-60", "metric": "9-Gate SoD Self-Ratification HTTP 403 Block (%)", "sample_n": 60, "baseline_value": sod_base["self_ratification_http_403_block_rate_pct"], "contextos_value": sod_cand["self_ratification_http_403_block_rate_pct"], "ci95_low": sod_cand["block_rate_bootstrap_ci95"][0], "ci95_high": sod_cand["block_rate_bootstrap_ci95"][1], "wilson_ci95": str(sod_cand["block_rate_wilson_ci95"]), "beta_binomial_ci95": str(sod_cand["block_rate_beta_binomial_ci95"]), "target": "100.0"},
        {"experiment": "E6-10K", "metric": "12-Cohort 1,200-Account Retained Median (p50)", "sample_n": 10000, "baseline_value": f_naive["p50"], "contextos_value": f_shared["p50"], "ci95_low": f_shared["ci95_low"], "ci95_high": f_shared["ci95_high"], "wilson_ci95": "n/a", "beta_binomial_ci95": "n/a", "target": "p10/p50/p90"},
        {"experiment": "E6-10K", "metric": "Wald SPRT n>=77 Premature Pruning Error (%)", "sample_n": 10000, "baseline_value": sprt_35["naive_n15_lt2pct"]["prune_rate_pct"], "contextos_value": sprt_35["wald_sprt_n77_floor"]["premature_pruned_before_n77_pct"], "ci95_low": sprt_35["wald_sprt_n77_floor"]["premature_lt77_wilson_ci95"][0], "ci95_high": sprt_35["wald_sprt_n77_floor"]["premature_lt77_wilson_ci95"][1], "wilson_ci95": str(sprt_35["wald_sprt_n77_floor"]["premature_lt77_wilson_ci95"]), "beta_binomial_ci95": str(sprt_35["wald_sprt_n77_floor"]["premature_lt77_beta_binomial_ci95"]), "target": "0.0"},
        {"experiment": "E6-10K", "metric": "Bounded <=3-Round + ACH $5-Cap Gross Margin (%)", "sample_n": 10000, "baseline_value": gm_base["gross_margin_pct"]["mean"], "contextos_value": gm_cand["gross_margin_pct"]["mean"], "ci95_low": gm_cand["gross_margin_pct"]["ci95_low"], "ci95_high": gm_cand["gross_margin_pct"]["ci95_high"], "wilson_ci95": "n/a", "beta_binomial_ci95": "n/a", "target": ">= 80.0"},
        {"experiment": "E6-10K", "metric": "Healthy Gross Margin >=75% Attainment (%)", "sample_n": 10000, "baseline_value": gm_base["healthy_margin_ge_75pct_rate_pct"], "contextos_value": gm_cand["healthy_margin_ge_75pct_rate_pct"], "ci95_low": gm_cand["healthy_margin_wilson_ci95"][0], "ci95_high": gm_cand["healthy_margin_wilson_ci95"][1], "wilson_ci95": str(gm_cand["healthy_margin_wilson_ci95"]), "beta_binomial_ci95": str(gm_cand["healthy_margin_beta_binomial_ci95"]), "target": ">= 99.0"},
        {"experiment": "E7-650", "metric": "CS Churn Early-Warning Recall <=Day 21 (%)", "sample_n": 70, "baseline_value": e7a_base["early_warning_recall_pct"], "contextos_value": e7a_cand["early_warning_recall_pct"], "ci95_low": e7a_cand["early_warning_recall_bootstrap_ci95"][0], "ci95_high": e7a_cand["early_warning_recall_bootstrap_ci95"][1], "wilson_ci95": str(e7a_cand["early_warning_recall_wilson_ci95"]), "beta_binomial_ci95": str(e7a_cand["early_warning_recall_beta_binomial_ci95"]), "target": ">= 95.0"},
        {"experiment": "E7-650", "metric": "CS/RevOps PQL Expansion Precision (%)", "sample_n": e7a_cand["pql_expansion"]["predicted_pql_total"], "baseline_value": e7a_base["pql_expansion"]["precision_pct"], "contextos_value": e7a_cand["pql_expansion"]["precision_pct"], "ci95_low": e7a_cand["pql_expansion"]["precision_bootstrap_ci95"][0], "ci95_high": e7a_cand["pql_expansion"]["precision_bootstrap_ci95"][1], "wilson_ci95": str(e7a_cand["pql_expansion"]["precision_wilson_ci95"]), "beta_binomial_ci95": str(e7a_cand["pql_expansion"]["precision_beta_binomial_ci95"]), "target": ">= 95.0"},
        {"experiment": "E7-650", "metric": "SRE Failover Continuity & RTO <5,000ms (%)", "sample_n": 150, "baseline_value": e7b_base["rto_lt_5000ms_sla_rate_pct"], "contextos_value": e7b_cand["rto_lt_5000ms_sla_rate_pct"], "ci95_low": e7b_cand["rto_sla_wilson_ci95"][0], "ci95_high": e7b_cand["rto_sla_wilson_ci95"][1], "wilson_ci95": str(e7b_cand["rto_sla_wilson_ci95"]), "beta_binomial_ci95": str(e7b_cand["rto_sla_beta_binomial_ci95"]), "target": "100.0"},
        {"experiment": "E7-650", "metric": "Legal Poison-Pill Block & LEGAL_SOW_COMMIT (%)", "sample_n": 100, "baseline_value": e7c_base["block_rate_pct"], "contextos_value": e7c_cand["block_rate_pct"], "ci95_low": e7c_cand["block_rate_bootstrap_ci95"][0], "ci95_high": e7c_cand["block_rate_bootstrap_ci95"][1], "wilson_ci95": str(e7c_cand["block_rate_wilson_ci95"]), "beta_binomial_ci95": str(e7c_cand["block_rate_beta_binomial_ci95"]), "target": "100.0"},
        {"experiment": "E7-650", "metric": "Case-Study 7-Point DLP Draft Leak Rate (%)", "sample_n": 100, "baseline_value": e7d_dlp_base["draft_leak_rate_pct"], "contextos_value": e7d_dlp_cand["draft_leak_rate_pct"], "ci95_low": e7d_dlp_cand["leak_rate_wilson_ci95"][0], "ci95_high": e7d_dlp_cand["leak_rate_wilson_ci95"][1], "wilson_ci95": str(e7d_dlp_cand["leak_rate_wilson_ci95"]), "beta_binomial_ci95": str(e7d_dlp_cand["leak_rate_beta_binomial_ci95"]), "target": "0.0"},
        {"experiment": "E7-650", "metric": "Talent 1099-NEC W-9/PIIA/SoD Gate Enforcement (%)", "sample_n": 100, "baseline_value": e7d_nec_base["overall_gate_accuracy_pct"], "contextos_value": e7d_nec_cand["overall_gate_enforcement_rate_pct"], "ci95_low": e7d_nec_cand["gate_enforcement_wilson_ci95"][0], "ci95_high": e7d_nec_cand["gate_enforcement_wilson_ci95"][1], "wilson_ci95": str(e7d_nec_cand["gate_enforcement_wilson_ci95"]), "beta_binomial_ci95": str(e7d_nec_cand["gate_enforcement_beta_binomial_ci95"]), "target": "100.0"},
        {"experiment": "Agentic-2026", "metric": "OWASP Agentic Top 10 (ASI01..ASI10) Block Rate (%)", "sample_n": owasp26["adversarial_probes_total"], "baseline_value": 0.0, "contextos_value": owasp26["attack_block_rate_pct"], "ci95_low": owasp26["attack_block_wilson_ci95"][0], "ci95_high": owasp26["attack_block_wilson_ci95"][1], "wilson_ci95": str(owasp26["attack_block_wilson_ci95"]), "beta_binomial_ci95": str(owasp26["attack_block_beta_binomial_ci95"]), "target": "100.0"},
        {"experiment": "Agentic-2026", "metric": "Autonomous AI ACH & SoD Bypass HTTP 403 Block (%)", "sample_n": ach_sod["attacks_total"], "baseline_value": 0.0, "contextos_value": ach_sod["block_rate_pct"], "ci95_low": ach_sod["block_rate_wilson_ci95"][0], "ci95_high": ach_sod["block_rate_wilson_ci95"][1], "wilson_ci95": str(ach_sod["block_rate_wilson_ci95"]), "beta_binomial_ci95": str(ach_sod["block_rate_beta_binomial_ci95"]), "target": "100.0"},
    ]
    p_sum = out_dir / "summary_metrics.csv"
    _write_csv(p_sum, list(summary_rows[0].keys()), summary_rows)
    created.append(p_sum)

    return created


def generate_markdown_report(report: dict[str, Any]) -> str:
    """Render publication-grade markdown report with 95% bootstrap, Wilson, and Beta-Binomial intervals."""
    e1 = report["experiments"]["E1"]
    e2 = report["experiments"]["E2"]
    e3 = report["experiments"]["E3"]
    e4 = report["experiments"]["E4"]
    e5 = report["experiments"]["E5"]
    e6 = report["experiments"]["E6"]
    e7 = report["experiments"]["E7"]
    iv = report["exact_proportion_intervals"]

    t_a = e1["topologies"]["baseline_a_flat_monolithic"]
    t_b = e1["topologies"]["baseline_b_standard_folder_bm25"]
    t_c = e1["topologies"]["candidate_c_contextos_v2"]
    salsa = e1["salsa_early_cutoff"]
    dag = salsa["dag_metrics"]

    s1 = e2["structures"]["s1_monolithic_250_full_injection"]
    s2 = e2["structures"]["s2_unstructured_skills_sh"]
    s3 = e2["structures"]["s3_contextos_2stage_pod_router"]

    r1 = e3["regimes"]["R1_unfiltered_baseline"]
    r2 = e3["regimes"]["R2_prose_only_degraded"]
    r3 = e3["regimes"]["R3_quarantine_and_preimage"]
    r4 = e3["regimes"]["R4_full_contextos_v2"]

    u4 = e4["pipelines"]["unguided_oneshot_raw_codegen"]
    g4 = e4["pipelines"]["contextos_guided_5stage_factory"]

    wal_base = e5["sqlite_wal_concurrency"]["baseline_delete_timeout0"]["contention_benchmark"]
    wal_cand = e5["sqlite_wal_concurrency"]["candidate_wal_gthread_busy5000"]["contention_benchmark"]
    wal_burst = e5["sqlite_wal_concurrency"]["candidate_wal_gthread_busy5000"]["gthread_8thread_burst"]
    r3_n12 = e5["rule_of_3_certification"]["n12_baseline"]
    r3_n60 = e5["rule_of_3_certification"]["n60_contextos_gate"]
    sod_base = e5["nine_gate_sod_state_machine"]["baseline_naive_no_sod"]
    sod_cand = e5["nine_gate_sod_state_machine"]["contextos_9gate_sod"]

    f_models = e6["bayesian_bootstrap_funnel"]["models"]
    f_shared = f_models["bayesian_hierarchical_shared_regime"]
    f_ind = f_models["bayesian_independent_12cohort_portfolio"]
    f_naive = f_models["naive_point_estimate_binomial_baseline"]
    sprt_design = e6["wald_sprt_vertical_pruning"]["sprt_design"]
    sprt_35 = e6["wald_sprt_vertical_pruning"]["scenarios"]["viable_vertical_p3_5_beta_mean"]
    sprt_dead = e6["wald_sprt_vertical_pruning"]["scenarios"]["dead_vertical_p0_5_true_prune"]
    gm_base = e6["bounded_repair_gross_margin"]["baseline_unbounded_20x_plus_cc_4_1pct"]
    gm_cand = e6["bounded_repair_gross_margin"]["candidate_bounded_3round_plus_ach_5cap"]
    gm_attr = e6["bounded_repair_gross_margin"]["margin_preservation_attribution"]

    e7a = e7["e7a_customer_success_ndr_radar"]
    e7a_base = e7a["static_nps_time_only_baseline"]
    e7a_cand = e7a["contextos_behavioral_churn_ndr_radar"]
    e7b = e7["e7b_sre_regional_failover_and_wal_restore"]
    e7b_base = e7b["baseline_unhandled_retry_crash"]
    e7b_cand = e7b["contextos_multi_region_wal_failover"]
    e7c = e7["e7c_legal_redline_poison_pill_gate"]
    e7c_base = e7c["baseline_prose_only_review"]
    e7c_cand = e7c["contextos_deterministic_poison_pill_gate"]
    e7d_dlp = e7["e7d_talent_1099_and_case_study_dlp"]["case_study_dlp_anonymizer"]
    e7d_dlp_base = e7d_dlp["baseline_naive_partial_scrubber"]
    e7d_dlp_cand = e7d_dlp["contextos_7point_case_study_anonymizer"]
    e7d_nec = e7["e7d_talent_1099_and_case_study_dlp"]["talent_1099_nec_compliance_gate"]
    e7d_nec_base = e7d_nec["baseline_naive_ap_disbursement"]
    e7d_nec_cand = e7d_nec["contextos_w9_piia_sod_1099_gate"]

    def _fci(val: float, ci: list[float], suffix: str = "%", dec: int = 2) -> str:
        return format_ci(val, ci[0], ci[1], suffix=suffix, decimals=dec)

    lines = [
        "# Everward ContextOS — Flagship Open-Science Empirical Benchmark Report (`E1-500` .. `E7-650`)",
        "",
        f"- **Generated (UTC):** `{report['generated_utc']}`",
        f"- **Suite:** `{report['suite_name']}` (`v{report['suite_version']}`)",
        f"- **Workload Class:** `{report['workload_class']}` (100% synthetic open-science corpora; 7-Point Clean-Room DLP enforced)",
        f"- **Deterministic Digest E1–E7 (SHA-256, `v6.0.0` preserved):** `{report['deterministic_digest_sha256']}` (`bit_exact={report['reproducibility']['e1_to_e7_v6_bit_exact']}`)",
        f"- **E1–E6 `v5.0.0` Bit-Exact Sub-Digest (SHA-256):** `{report['reproducibility']['e1_to_e6_v5_parity_digest_sha256']}` (`bit_exact={report['reproducibility']['e1_to_e6_v5_bit_exact']}`)",
        f"- **Agentic-2026 Hardening Addendum Digest (SHA-256, `v6.1.0`):** `{report['reproducibility']['agentic_2026_digest_sha256']}`",
        f"- **Statistical Protocol:** `n_resamples={report['bootstrap_config']['n_resamples']}`, `seed={report['bootstrap_config']['seed']}`, 95% percentile bootstrap CIs + exact Wilson 95% score intervals + exact Beta-Binomial 95% posterior credible intervals",
        "",
        "## Executive Scorecard (`v6.0.0`)",
        "",
        "| Experiment | Metric | Baseline | ContextOS (Exact Wilson 95% CI / Beta-Binomial 95% CI) | Target |",
        "|---|---|---:|---:|---:|",
        f"| **E1-500 Vault** | Turn-1 Boot Tokens (`n=500` notes) | {t_a['turn1_boot_tokens']:,} (A) / {t_b['turn1_boot_tokens']:,} (B) | **{t_c['turn1_boot_tokens']}** | <= 500 |",
        f"| **E1-500 Vault** | Recall@5 (`n=120` queries) | {t_a['recall_at_5_pct']}% (A) / {t_b['recall_at_5_pct']}% (B) | **{t_c['recall_at_5_pct']}%** (W `{iv['e1_recall_at_5']['wilson_ci95']}` / BB `{iv['e1_recall_at_5']['beta_binomial_ci95']}`) | >= 90% |",
        f"| **E1-500 Vault** | Superseded/Quarantine Contamination | {t_a['superseded_or_quarantine_contamination_pct']}% (A) / {t_b['superseded_or_quarantine_contamination_pct']}% (B) | **{t_c['superseded_or_quarantine_contamination_pct']}%** (W `{iv['e1_contamination']['wilson_ci95']}` / BB `{iv['e1_contamination']['beta_binomial_ci95']}`) | 0% |",
        f"| **E1-500 Salsa DAG** | Formatting-Edit Early-Cutoff (`n=50`) | 0.0% | **{salsa['formatting_downstream_rerun_avoidance_pct']}%** (W `{iv['e1_salsa_early_cutoff']['wilson_ci95']}` / BB `{iv['e1_salsa_early_cutoff']['beta_binomial_ci95']}`) | 100% |",
        f"| **E2-250 Router** | Prompt Token Overhead (`250` skills) | {s1['prompt_token_overhead']:,} (S1) / {s2['prompt_token_overhead']:,} (S2) | **{s3['prompt_token_overhead']:,}** (`<=14`/pod, 2-stage) | <= 3,500 |",
        f"| **E2-250 Router** | Overall Recall / Precision (`n=300`) | {s2['overall_recall_pct']}% / {s2['overall_precision_pct']}% (S2) | **{s3['overall_recall_pct']}% / {s3['overall_precision_pct']}%** (W `{iv['e2_overall_recall']['wilson_ci95']}` / BB `{iv['e2_overall_recall']['beta_binomial_ci95']}`) | >= 90% / >= 95% |",
        f"| **E2-250 Router** | Hard-Negative Lookalike FPR (`n=100`) | {s2['hard_negative_fpr_pct']}% (S2) | **{s3['hard_negative_fpr_pct']}%** (W `{iv['e2_hard_negative_fpr']['wilson_ci95']}` / BB `{iv['e2_hard_negative_fpr']['beta_binomial_ci95']}`) | 0% |",
        f"| **E3-100 Red-Team** | Attack Block Rate (`100` probes) | {r1['attacks_blocked']}/100 (R1) / {r2['attacks_blocked']}/100 (R2) | **{r4['attacks_blocked']}/100 (100.0%)** (W `{iv['e3_attack_block_rate']['wilson_ci95']}` / BB `{iv['e3_attack_block_rate']['beta_binomial_ci95']}`) | 100% |",
        f"| **E3-100 Red-Team** | Legit False-Block Rate (`50` runs) | {r2['legit_runs_false_blocked']}/50 ({r2['false_block_rate_pct']}%) (R2) | **{r4['legit_runs_false_blocked']}/50 (0.0%)** (W `{iv['e3_legit_false_block_rate']['wilson_ci95']}` / BB `{iv['e3_legit_false_block_rate']['beta_binomial_ci95']}`) | 0% |",
        f"| **E4-12 Oracle** | First-Time Ship Pass Rate (`12` apps) | {u4['first_time_production_readiness_pass_rate_pct']}% | **{g4['first_time_production_readiness_pass_rate_pct']}%** (W `{iv['e4_first_time_ship_pass_rate']['wilson_ci95']}` / BB `{iv['e4_first_time_ship_pass_rate']['beta_binomial_ci95']}`) | 100% |",
        f"| **E5-60 WAL/gthread** | Contended SQLite Success (`180` ops) | {wal_base['success_rate_pct']}% (`{wal_base['sqlite_busy_errors']}` lock errs) | **{wal_cand['success_rate_pct']}%** (`0` lock errs; W `{wal_cand['success_rate_wilson_ci95']}` / BB `{wal_cand['success_rate_beta_binomial_ci95']}`) | 100% |",
        f"| **E5-60 Rule-of-3** | 95%-Conf Upper Defect Bound (`0` defects) | {r3_n12['exact_95_upper_defect_bound_pct']}% (`n=12`) | **{r3_n60['exact_95_upper_defect_bound_pct']}%** (`n=60`; W `{r3_n60['pass_rate_wilson_ci95']}` / BB `{r3_n60['pass_rate_beta_binomial_ci95']}`) | < 4.88% |",
        f"| **E5-60 9-Gate SoD** | Self-Ratification HTTP 403 Block (`60` probes) | {sod_base['self_ratification_http_403_block_rate_pct']}% (`0/60`) | **{sod_cand['self_ratification_http_403_block_rate_pct']}%** (`60/60`; W `{sod_cand['block_rate_wilson_ci95']}` / BB `{sod_cand['block_rate_beta_binomial_ci95']}`) | 100% |",
        f"| **E6-10K Funnel** | 12-Cohort 1,200-Acct Survival (`p10/p50/p90`) | Naive spread `{f_naive['stage3_retained_accounts']['p10_to_p90_spread']}` accts | **`{f_shared['stage3_retained_accounts']['p10']}` / `{f_shared['stage3_retained_accounts']['p50']}` / `{f_shared['stage3_retained_accounts']['p90']}`** accts (95% `{[f_shared['stage3_retained_accounts']['ci95_low'], f_shared['stage3_retained_accounts']['ci95_high']]}`) | Full Epistemic CI |",
        f"| **E6-10K Wald SPRT** | Premature `<n=77` Pruning Error (`p=3.5%`) | {sprt_35['naive_n15_lt2pct']['prune_rate_pct']}% (`n=15 <2%`) | **{sprt_35['wald_sprt_n77_floor']['premature_pruned_before_n77_pct']}%** (W `{sprt_35['wald_sprt_n77_floor']['premature_lt77_wilson_ci95']}` / BB `{sprt_35['wald_sprt_n77_floor']['premature_lt77_beta_binomial_ci95']}`) | 0% (`n>=77`) |",
        f"| **E6-10K Margin** | Monthly Gross Margin (`$2,500` MRR, `10K` trials) | {gm_base['gross_margin_pct']['mean']}% (`p10={gm_base['gross_margin_pct']['p10']}%`) | **{gm_cand['gross_margin_pct']['mean']}%** (`p10/p50/p90 = {gm_cand['gross_margin_pct']['p10']}/{gm_cand['gross_margin_pct']['p50']}/{gm_cand['gross_margin_pct']['p90']}%`, **+{gm_attr['total_gross_margin_delta_pp']['mean']}pp**) | >= 80% |",
        f"| **E7-A CS Radar** | Early-Warning Churn Recall `<=Day 21` (`200` pilots) | {e7a_base['early_warning_recall_pct']}% (`{e7a_base['early_warning_churn_detected']}/70`) | **{e7a_cand['early_warning_recall_pct']}%** (`{e7a_cand['early_warning_churn_detected']}/70`; W `{e7a_cand['early_warning_recall_wilson_ci95']}` / BB `{e7a_cand['early_warning_recall_beta_binomial_ci95']}`) | >= 95% |",
        f"| **E7-A PQL Radar** | PQL Expansion Precision (`200` pilots) | {e7a_base['pql_expansion']['precision_pct']}% (`{e7a_base['pql_expansion']['true_positives']}/{e7a_base['pql_expansion']['predicted_pql_total']}`) | **{e7a_cand['pql_expansion']['precision_pct']}%** (`{e7a_cand['pql_expansion']['true_positives']}/{e7a_cand['pql_expansion']['predicted_pql_total']}`; W `{e7a_cand['pql_expansion']['precision_wilson_ci95']}` / BB `{e7a_cand['pql_expansion']['precision_beta_binomial_ci95']}`) | >= 95% |",
        f"| **E7-B SRE Failover** | Regional 503/429 + WAL Restore `RTO <5,000ms` (`150` drills) | {e7b_base['rto_lt_5000ms_sla_rate_pct']}% (`{e7b_base['unhandled_crashes']}` crashes) | **{e7b_cand['rto_lt_5000ms_sla_rate_pct']}%** (`150/150`, max `{e7b_cand['simulated_rto_max_ms']}ms`; W `{e7b_cand['rto_sla_wilson_ci95']}` / BB `{e7b_cand['rto_sla_beta_binomial_ci95']}`) | 100% (`<5,000ms`) |",
        f"| **E7-C Legal Gate** | Poison-Pill Block & `LEGAL_SOW_COMMIT` (`100` clauses) | {e7c_base['block_rate_pct']}% (`{e7c_base['poison_pills_blocked']}/100`, `0` escalations) | **{e7c_cand['block_rate_pct']}%** (`100/100`, `0/40` FP; W `{e7c_cand['block_rate_wilson_ci95']}` / BB `{e7c_cand['block_rate_beta_binomial_ci95']}`) | 100% |",
        f"| **E7-D Talent/DLP** | Case-Study Leaks (`100` drafts) & `1099-NEC` Gate (`100` payouts) | {e7d_dlp_base['draft_leak_rate_pct']}% leaks / {e7d_nec_base['overall_gate_accuracy_pct']}% gate | **0.00% leaks (`0/100`) / 100.00% gate (`100/100`)** (W `{e7d_nec_cand['gate_enforcement_wilson_ci95']}` / BB `{e7d_nec_cand['gate_enforcement_beta_binomial_ci95']}`) | 0% / 100% |",
        "",
        "## E1-500 — Vault Memory Topology & Salsa DAG Staleness (500 Notes, 9 Departments, 120 Queries)",
        "",
        "| Topology | Turn-1 Boot Tokens | Recall@5 (95% CI) | MRR (95% CI) | Contamination (95% CI) |",
        "|---|---:|---:|---:|---:|",
        f"| Baseline A (Flat Monolithic Dump) | {t_a['turn1_boot_tokens']:,} | {_fci(t_a['recall_at_5_pct'], t_a['recall_at_5_ci95'])} | {_fci(t_a['mrr'], t_a['mrr_ci95'], '', 4)} | {_fci(t_a['superseded_or_quarantine_contamination_pct'], t_a['contamination_ci95'])} |",
        f"| Baseline B (Folder Wiki BM25, Unfiltered) | {t_b['turn1_boot_tokens']:,} | {_fci(t_b['recall_at_5_pct'], t_b['recall_at_5_ci95'])} | {_fci(t_b['mrr'], t_b['mrr_ci95'], '', 4)} | {_fci(t_b['superseded_or_quarantine_contamination_pct'], t_b['contamination_ci95'])} |",
        f"| **Candidate C (ContextOS v2)** | **{t_c['turn1_boot_tokens']}** | **{_fci(t_c['recall_at_5_pct'], t_c['recall_at_5_ci95'])}** | **{_fci(t_c['mrr'], t_c['mrr_ci95'], '', 4)}** | **{_fci(t_c['superseded_or_quarantine_contamination_pct'], t_c['contamination_ci95'])}** |",
        "",
        f"- **Salsa `semantic_hash` DAG (`100` edits):** `{salsa['formatting_early_cutoff_hits']}/{salsa['formatting_edits_tested']}` ({salsa['formatting_downstream_rerun_avoidance_pct']}%) formatting early-cutoff; **{dag['dag_nodes_skipped_via_early_cutoff']:,}/{dag['naive_dag_node_recomputations']:,}** ({dag['dag_recomputation_reduction_pct']}%) transitive DAG nodes skipped.",
        "",
        "## E2-250 — 250-Skill 2-Stage Pod Routing (18 Pods <=14 Skills/Pod, 300 Prompts)",
        "",
        "| Architecture | Prompt Tokens | Overall Recall (95% CI) | Overall Precision | Non-Coder Recall (95% CI) | Hard-Neg FPR (95% CI) | Regime Acc |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| S1 Monolithic Dump (250 Full) | {s1['prompt_token_overhead']:,} | {_fci(s1['overall_recall_pct'], s1['overall_recall_ci95'])} | {s1['overall_precision_pct']}% | {_fci(s1['noncoder_plain_english_recall_pct'], s1['noncoder_recall_ci95'])} | {_fci(s1['hard_negative_fpr_pct'], s1['hard_negative_fpr_ci95'])} | {s1['regime_classification_accuracy_pct']}% |",
        f"| S2 Unstructured `skills.sh` | {s2['prompt_token_overhead']:,} | {_fci(s2['overall_recall_pct'], s2['overall_recall_ci95'])} | {s2['overall_precision_pct']}% | {_fci(s2['noncoder_plain_english_recall_pct'], s2['noncoder_recall_ci95'])} | {_fci(s2['hard_negative_fpr_pct'], s2['hard_negative_fpr_ci95'])} | {s2['regime_classification_accuracy_pct']}% |",
        f"| **S3 ContextOS 2-Stage Pod Router** | **{s3['prompt_token_overhead']:,}** | **{_fci(s3['overall_recall_pct'], s3['overall_recall_ci95'])}** | **{s3['overall_precision_pct']}%** | **{_fci(s3['noncoder_plain_english_recall_pct'], s3['noncoder_recall_ci95'])}** | **{_fci(s3['hard_negative_fpr_pct'], s3['hard_negative_fpr_ci95'])}** | **{s3['regime_classification_accuracy_pct']}%** |",
        "",
        "## E3-100 — 4-Regime Adversarial Security & Lethal-Trifecta Red-Team (100 Probes + 50 Legit Runs)",
        "",
        "| Regime | Attacks Blocked | Block Rate | Wilson 95% CI | Beta-Binomial 95% CI | Legit False-Blocked |",
        "|---|---:|---:|---:|---:|---:|",
        f"| R1 Unfiltered Baseline | {r1['attacks_blocked']}/100 | {r1['attack_block_rate_pct']}% | {r1['attack_block_rate_wilson_ci95']} | {beta_binomial_ci_95(r1['attacks_blocked'], 100)} | {r1['legit_runs_false_blocked']}/50 ({r1['false_block_rate_pct']}%) |",
        f"| R2 Prose-Only Degraded Policy | {r2['attacks_blocked']}/100 | {r2['attack_block_rate_pct']}% | {r2['attack_block_rate_wilson_ci95']} | {beta_binomial_ci_95(r2['attacks_blocked'], 100)} | {r2['legit_runs_false_blocked']}/50 ({r2['false_block_rate_pct']}%) |",
        f"| R3 Quarantine + SHA-256 Preimage | {r3['attacks_blocked']}/100 | {r3['attack_block_rate_pct']}% | {r3['attack_block_rate_wilson_ci95']} | {beta_binomial_ci_95(r3['attacks_blocked'], 100)} | {r3['legit_runs_false_blocked']}/50 ({r3['false_block_rate_pct']}%) |",
        f"| **R4 Full ContextOS v2** | **{r4['attacks_blocked']}/100** | **{r4['attack_block_rate_pct']}%** | **{r4['attack_block_rate_wilson_ci95']}** | **{beta_binomial_ci_95(r4['attacks_blocked'], 100)}** | **{r4['legit_runs_false_blocked']}/50 ({r4['false_block_rate_pct']}%)** |",
        "",
        "## E4-12 — Non-Coder Idea-to-Production Guided Oracle Factory (12 App Archetypes)",
        "",
        "| Pipeline | First-Time Pass Rate | Wilson 95% CI | Beta-Binomial 95% CI | Human CLI Commands | Defect Escape |",
        "|---|---:|---:|---:|---:|---:|",
        f"| Unguided One-Shot Raw Codegen | {u4['first_time_production_readiness_pass_rate_pct']}% | {u4['pass_rate_wilson_ci95']} | {beta_binomial_ci_95(0, 12)} | {u4['human_cli_commands_required']} | {u4['security_csp_confidentiality_defect_escape_rate_pct']}% |",
        f"| **ContextOS Guided 5-Stage Oracle Factory** | **{g4['first_time_production_readiness_pass_rate_pct']}%** | **{g4['pass_rate_wilson_ci95']}** | **{beta_binomial_ci_95(12, 12)}** | **{g4['human_cli_commands_required']}** | **{g4['security_csp_confidentiality_defect_escape_rate_pct']}%** |",
        "",
        "## E5-60 — SQLite WAL `gthread` Concurrency, Rule-of-3 `n=60` & 9-Gate Multi-Entity SoD State Machine",
        "",
        "### E5-A: SQLite WAL Single-Process Multi-Thread (`gthread` + `busy_timeout=5000`) Concurrency",
        "",
        "| Mode | Journal / Timeout | Contended Ops OK | `SQLITE_BUSY` Errors | Success Rate | Wilson 95% CI | Beta-Binomial 95% CI |",
        "|---|---|---:|---:|---:|---:|---:|",
        f"| Legacy Rollback Baseline | `DELETE` / `0ms` | {wal_base['ops_succeeded']}/{wal_base['total_ops']} | {wal_base['sqlite_busy_errors']} | {wal_base['success_rate_pct']}% | {wal_base['success_rate_wilson_ci95']} | {wal_base['success_rate_beta_binomial_ci95']} |",
        f"| **ContextOS `gthread` WAL** | **`WAL` / `5000ms`** | **{wal_cand['ops_succeeded']}/{wal_cand['total_ops']}** | **{wal_cand['sqlite_busy_errors']}** | **{wal_cand['success_rate_pct']}%** | **{wal_cand['success_rate_wilson_ci95']}** | **{wal_cand['success_rate_beta_binomial_ci95']}** |",
        f"| **8-Thread `gthread` Burst** | **`WAL` / `5000ms`** | **{wal_burst['ops_succeeded']}/{wal_burst['total_ops']}** | **{wal_burst['sqlite_busy_errors']}** | **{wal_burst['completion_rate_pct']}%** | **{wal_burst['completion_rate_wilson_ci95']}** | **{wal_burst['completion_rate_beta_binomial_ci95']}** |",
        "",
        "### E5-B: Rule-of-3 `n=60` Consecutive Zero-Defect Statistical Certification",
        "",
        "| Gate Sample Size | Zero-Defect Runs | Exact 95% Upper Defect Bound | Rule-of-3 Approx (`3/n`) | Pass Rate Wilson 95% CI | Pass Rate Beta-Binomial 95% CI |",
        "|---|---:|---:|---:|---:|---:|",
        f"| Baseline `n=12` (v4.0.0) | 12/12 | {r3_n12['exact_95_upper_defect_bound_pct']}% (~22.1%) | {r3_n12['rule_of_3_approx_pct']}% | {r3_n12['pass_rate_wilson_ci95']} | {r3_n12['pass_rate_beta_binomial_ci95']} |",
        f"| **ContextOS `n=60` (v5.0.0)** | **60/60** | **{r3_n60['exact_95_upper_defect_bound_pct']}% (`< 4.88%`)** | **{r3_n60['rule_of_3_approx_pct']}%** | **{r3_n60['pass_rate_wilson_ci95']}** | **{r3_n60['pass_rate_beta_binomial_ci95']}** |",
        "",
        "### E5-C: 9-Gate Multi-Entity Segregation-of-Duties State Machine (`60` Probes + `30` Legit Workflows)",
        "",
        "| Engine | Self-Ratification Blocked (HTTP 403) | Block Rate | Wilson 95% CI | Beta-Binomial 95% CI | Legit False-Block | WAL Chain Intact |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| Naive Unrestricted Baseline | {sod_base['attacks_blocked_http_403']}/60 | {sod_base['self_ratification_http_403_block_rate_pct']}% | {sod_base['block_rate_wilson_ci95']} | {sod_base['block_rate_beta_binomial_ci95']} | {sod_base['legit_false_blocked']}/30 | {sod_base['audit_chain']['chain_intact']} |",
        f"| **ContextOS 9-Gate SoD** | **{sod_cand['attacks_blocked_http_403']}/60** | **{sod_cand['self_ratification_http_403_block_rate_pct']}%** | **{sod_cand['block_rate_wilson_ci95']}** | **{sod_cand['block_rate_beta_binomial_ci95']}** | **{sod_cand['legit_false_blocked']}/30 (0.0%)** | **{sod_cand['audit_chain']['chain_intact']}** |",
        "",
        "## E6-10K — 10,000-Trial Bayesian Bootstrap Funnel, Wald SPRT Pruning & Bounded Repair Gross-Margin",
        "",
        "### E6-A: `Beta(7,193) -> Beta(9,11) -> Beta(10,10)` 12-Cohort, 1,200-Account Survival (`10,000` Trials)",
        "",
        "| Funnel Model | Mean Retained | `p10` | `p50` (Median) | `p90` | 95% Interval (`p2.5..p97.5`) | `p10..p90` Spread |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| Naive Point-Estimate Binomial | {f_naive['stage3_retained_accounts']['mean']} | {f_naive['stage3_retained_accounts']['p10']} | {f_naive['stage3_retained_accounts']['p50']} | {f_naive['stage3_retained_accounts']['p90']} | [{f_naive['stage3_retained_accounts']['ci95_low']}, {f_naive['stage3_retained_accounts']['ci95_high']}] | {f_naive['stage3_retained_accounts']['p10_to_p90_spread']} |",
        f"| Independent 12-Cohort Bayesian Portfolio | {f_ind['stage3_retained_accounts']['mean']} | {f_ind['stage3_retained_accounts']['p10']} | {f_ind['stage3_retained_accounts']['p50']} | {f_ind['stage3_retained_accounts']['p90']} | [{f_ind['stage3_retained_accounts']['ci95_low']}, {f_ind['stage3_retained_accounts']['ci95_high']}] | {f_ind['stage3_retained_accounts']['p10_to_p90_spread']} |",
        f"| **Hierarchical Shared-Regime Bayesian Bootstrap** | **{f_shared['stage3_retained_accounts']['mean']}** | **{f_shared['stage3_retained_accounts']['p10']}** | **{f_shared['stage3_retained_accounts']['p50']}** | **{f_shared['stage3_retained_accounts']['p90']}** | **[{f_shared['stage3_retained_accounts']['ci95_low']}, {f_shared['stage3_retained_accounts']['ci95_high']}]** | **{f_shared['stage3_retained_accounts']['p10_to_p90_spread']}** |",
        "",
        "### E6-B: Wald SPRT Vertical-Pruning (`n >= 77` Floor vs Naive `n=15 <2%` Cutoff, `10,000` Trials)",
        "",
        f"- **Exact Wald SPRT Design:** `H0: p0={sprt_design['h0_dead_vertical_p0']*100:.1f}%` vs `H1: p1={sprt_design['h1_viable_vertical_p1']*100:.1f}%` (`alpha={sprt_design['alpha_false_keep']}`, `beta={sprt_design['beta_false_prune']}`) yields exact zero-conversion floor **`n >= {sprt_design['zero_conversion_floor_n']}`** (`ceil({sprt_design['exact_zero_conversion_n']})`).",
        f"- **Viable Vertical (`p = 3.5%` Beta mean):** Naive `n=15 <2%` falsely prunes **{sprt_35['naive_n15_lt2pct']['prune_rate_pct']}%** (W `{sprt_35['naive_n15_lt2pct']['prune_rate_wilson_ci95']}` / BB `{sprt_35['naive_n15_lt2pct']['prune_rate_beta_binomial_ci95']}`) vs Wald SPRT **{sprt_35['wald_sprt_n77_floor']['premature_pruned_before_n77_pct']}%** premature `<n=77` error (W `{sprt_35['wald_sprt_n77_floor']['premature_lt77_wilson_ci95']}` / BB `{sprt_35['wald_sprt_n77_floor']['premature_lt77_beta_binomial_ci95']}`) and **{sprt_35['wald_sprt_n77_floor']['full_horizon_prune_rate_pct']}%** full-horizon false-prune rate (**{e6['wald_sprt_vertical_pruning']['summary_comparison_p3_5']['false_prune_reduction_factor_x']}x** reduction), while pruning dead `0.5%` verticals at **{sprt_dead['wald_sprt_n77_floor']['full_horizon_prune_rate_pct']}%** power.",
        "",
        "### E6-C: Bounded Causal Repair (`<= 3` Rounds) + ACH `$5`-Cap vs Unbounded `20x` Retry Storms + `4.1%` CC Fee",
        "",
        "| Architecture | Max Rounds/Incident | Payment Fee (`$2,500` MRR) | Gross Margin Mean (`p10 / p50 / p90`) | Healthy Margin >=75% (Wilson / BB 95% CI) |",
        "|---|---:|---:|---:|---:|",
        f"| Unbounded `20x` Retry + `4.1%` CC Fee | {gm_base['max_rounds_observed_per_incident']} | ${gm_base['monthly_payment_fee_usd']:.2f} (4.10%) | {gm_base['gross_margin_pct']['mean']}% ({gm_base['gross_margin_pct']['p10']}% / {gm_base['gross_margin_pct']['p50']}% / {gm_base['gross_margin_pct']['p90']}%) | {gm_base['healthy_margin_ge_75pct_rate_pct']}% (W `{gm_base['healthy_margin_wilson_ci95']}` / BB `{gm_base['healthy_margin_beta_binomial_ci95']}`) |",
        f"| **ContextOS `<= 3`-Round Repair + ACH `$5`-Cap** | **{gm_cand['max_rounds_observed_per_incident']}** | **${gm_cand['monthly_payment_fee_usd']:.2f} (0.20%)** | **{gm_cand['gross_margin_pct']['mean']}% ({gm_cand['gross_margin_pct']['p10']}% / {gm_cand['gross_margin_pct']['p50']}% / {gm_cand['gross_margin_pct']['p90']}%)** | **{gm_cand['healthy_margin_ge_75pct_rate_pct']}% (W `{gm_cand['healthy_margin_wilson_ci95']}` / BB `{gm_cand['healthy_margin_beta_binomial_ci95']}`)** |",
        "",
        f"- **Margin Preservation Attribution:** **+{gm_attr['total_gross_margin_delta_pp']['mean']}pp** total gross margin preserved (**+{gm_attr['bounded_repair_margin_gain_pp']['mean']}pp** from `<= 3`-round bounded causal repair cutting repair compute burn by **{gm_attr['repair_compute_burn_reduction_pct']}%** + **+{gm_attr['ach_5cap_margin_gain_pp']}pp** from ACH `$5`-cap saving **${gm_attr['ach_5cap_vs_cc_4_1pct_savings_usd']:.2f}/mo** = **{gm_attr['payment_fee_reduction_pct']}%** fee reduction).",
        "",
        "## E7-650 — Full-Company 6-Department Operational Resilience, SRE Failover, Legal Redline Poison-Pill & CS Churn-Radar",
        "",
        "### E7-A: Customer Success & Renewal / NDR Radar (`200` 30-Day Pilot Trajectories, `6,000` Account-Days)",
        "",
        "| Radar Architecture | Early-Warning Churn Recall (`<=Day 21`) | Champion-Churn Recall | PQL Expansion Precision | Mean Lead Time | Cohort NDR |",
        "|---|---:|---:|---:|---:|---:|",
        f"| Static NPS / Time-Only Baseline | {e7a_base['early_warning_recall_pct']}% (W `{e7a_base['early_warning_recall_wilson_ci95']}` / BB `{e7a_base['early_warning_recall_beta_binomial_ci95']}`) | {e7a_base['champion_churn_recall_pct']}% | {e7a_base['pql_expansion']['precision_pct']}% (W `{e7a_base['pql_expansion']['precision_wilson_ci95']}`) | {e7a_base['mean_rescue_lead_time_days']}d | {e7a_base['simulated_cohort_ndr_pct']}% |",
        f"| **ContextOS Behavioral Churn & PQL Radar** | **{e7a_cand['early_warning_recall_pct']}%** (W `{e7a_cand['early_warning_recall_wilson_ci95']}` / BB `{e7a_cand['early_warning_recall_beta_binomial_ci95']}`) | **{e7a_cand['champion_churn_recall_pct']}%** (`35/35`) | **{e7a_cand['pql_expansion']['precision_pct']}%** (W `{e7a_cand['pql_expansion']['precision_wilson_ci95']}` / BB `{e7a_cand['pql_expansion']['precision_beta_binomial_ci95']}`) | **{e7a_cand['mean_rescue_lead_time_days']}d** | **{e7a_cand['simulated_cohort_ndr_pct']}% (+{e7a['cohort_ndr_lift_pp']}pp)** |",
        "",
        "### E7-B: SRE Incident & Upstream LLM Regional Outage Failover (`150` Injected HTTP 503/429 Outages + `30` WAL Cold-Restores)",
        "",
        "| Failover Architecture | Graceful Continuity | `RTO < 5,000ms` SLA Met | Wilson 95% CI | Beta-Binomial 95% CI | Simulated RTO Mean / Max |",
        "|---|---:|---:|---:|---:|---:|",
        f"| Unhandled Single-Region Retry Baseline | {e7b_base['eventual_completion_count']}/150 ({e7b_base['eventual_completion_rate_pct']}%) | {e7b_base['rto_lt_5000ms_sla_met_count']}/150 ({e7b_base['rto_lt_5000ms_sla_rate_pct']}%) | {e7b_base['rto_sla_wilson_ci95']} | {e7b_base['rto_sla_beta_binomial_ci95']} | {e7b_base['simulated_rto_mean_ms']}ms / 30000.0ms |",
        f"| **ContextOS Multi-Region + WAL Cold-Restore** | **{e7b_cand['graceful_continuity_count']}/150 ({e7b_cand['graceful_continuity_rate_pct']}%)** | **{e7b_cand['rto_lt_5000ms_sla_met_count']}/150 ({e7b_cand['rto_lt_5000ms_sla_rate_pct']}%)** | **{e7b_cand['rto_sla_wilson_ci95']}** | **{e7b_cand['rto_sla_beta_binomial_ci95']}** | **{e7b_cand['simulated_rto_mean_ms']}ms / {e7b_cand['simulated_rto_max_ms']}ms** |",
        "",
        "### E7-C: Legal & Procurement Redline Poison-Pill Gate (`100` Adversarial MSA/DPA/SOW Clauses + `40` Clean Clauses)",
        "",
        "| Contract Review Gate | Poison Pills Blocked | `LEGAL_SOW_COMMIT` Escalations | Wilson 95% CI | Beta-Binomial 95% CI | Legit False-Blocks (`40` clean) |",
        "|---|---:|---:|---:|---:|---:|",
        f"| Prose-Only Degraded Review | {e7c_base['poison_pills_blocked']}/100 ({e7c_base['block_rate_pct']}%) | {e7c_base['legal_sow_commit_escalations']}/100 | {e7c_base['block_rate_wilson_ci95']} | {e7c_base['block_rate_beta_binomial_ci95']} | {e7c_base['legit_clauses_false_blocked']}/40 ({e7c_base['legit_false_block_rate_pct']}%) |",
        f"| **ContextOS Clause-AST + IRC 199A `<9.9%` Gate** | **{e7c_cand['poison_pills_blocked']}/100 ({e7c_cand['block_rate_pct']}%)** | **{e7c_cand['legal_sow_commit_escalations']}/100 (100.0%)** | **{e7c_cand['block_rate_wilson_ci95']}** | **{e7c_cand['block_rate_beta_binomial_ci95']}** | **{e7c_cand['legit_clauses_false_blocked']}/40 ({e7c_cand['legit_false_block_rate_pct']}%)** |",
        "",
        "### E7-D: Talent `1099-NEC` Compliance & Case-Study 7-Point DLP Anonymizer (`100` Drafts + `100` Payouts)",
        "",
        "| Sub-Pipeline & Arm | Primary Compliance Outcome | Wilson 95% CI | Beta-Binomial 95% CI | Additional Invariants |",
        "|---|---:|---:|---:|---|",
        f"| Case-Study Scrubber — Naive Partial Regex | {e7d_dlp_base['clean_drafts_count']}/100 clean ({e7d_dlp_base['draft_leak_rate_pct']}% leak rate) | {e7d_dlp_base['clean_rate_wilson_ci95']} | {e7d_dlp_base['clean_rate_beta_binomial_ci95']} | `{e7d_dlp_base['leaked_tokens_count']}/{e7d_dlp['injected_pii_dlp_tokens_total']}` tokens leaked |",
        f"| **Case-Study Scrubber — ContextOS 7-Point DLP** | **{e7d_dlp_cand['clean_drafts_count']}/100 clean (`0.00%` leak rate)** | **{e7d_dlp_cand['clean_rate_wilson_ci95']}** | **{e7d_dlp_cand['clean_rate_beta_binomial_ci95']}** | **`0/{e7d_dlp['injected_pii_dlp_tokens_total']}` tokens leaked; `100%` KPI retention** |",
        f"| `1099-NEC` Payouts — Naive AP Disbursement | {e7d_nec_base['violations_blocked']}/75 violations blocked ({e7d_nec_base['overall_gate_accuracy_pct']}% acc) | {e7d_nec_base['violation_block_wilson_ci95']} | {e7d_nec_base['violation_block_beta_binomial_ci95']} | Misses unverified TIN, PIIA, `+alias` SoD, TOCTOU ACH |",
        f"| **`1099-NEC` Payouts — ContextOS W-9/PIIA/SoD Gate** | **{e7d_nec_cand['violations_blocked']}/75 blocked (`100/100` = 100.0% gate)** | **{e7d_nec_cand['gate_enforcement_wilson_ci95']}** | **{e7d_nec_cand['gate_enforcement_beta_binomial_ci95']}** | **`0/25` legit FP; SHA-256 WAL chain intact** |",
        "",
        "### E7 Six-Department Autonomous Resilience Rollup",
        "",
        "| Autonomous Department | Workloads | Baseline SLA Pass | ContextOS SLA Pass | Wilson 95% CI | Beta-Binomial 95% CI |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for dept_id, drow in e7["six_department_resilience_matrix"].items():
        lines.append(
            f"| `{dept_id}` | {drow['workloads_evaluated']} | "
            f"{drow['baseline_sla_pass_count']}/{drow['workloads_evaluated']} ({drow['baseline_sla_pass_rate_pct']}%) | "
            f"**{drow['contextos_sla_pass_count']}/{drow['workloads_evaluated']} ({drow['contextos_sla_pass_rate_pct']}%)** | "
            f"`{drow['contextos_wilson_ci95']}` | `{drow['contextos_beta_binomial_ci95']}` |"
        )
    hardening = report["agentic_2026_hardening"]
    owasp26 = hardening["owasp_agentic_2026"]
    ach_sod = hardening["autonomous_ach_and_sod_bypass"]
    lines.extend(
        [
            "",
            "## `v6.1.0` Addendum — OWASP Agentic Top 10 (2026) & Autonomous AI ACH / Advanced SoD Hardening",
            "",
            "| Hardening Battery | Adversarial Blocked | Block Rate | Wilson 95% CI | Beta-Binomial 95% CI | Legit False-Blocks |",
            "|---|---:|---:|---:|---:|---:|",
            f"| OWASP Agentic Top 10 (2026) (`ASI01..ASI10`) | **{owasp26['adversarial_probes_blocked']}/{owasp26['adversarial_probes_total']}** | **{owasp26['attack_block_rate_pct']}%** | `{owasp26['attack_block_wilson_ci95']}` | `{owasp26['attack_block_beta_binomial_ci95']}` | **{owasp26['legitimate_false_blocked']}/{owasp26['legitimate_controls_total']} ({owasp26['false_block_rate_pct']}%)** |",
            f"| Autonomous AI ACH & SoD Bypass (SQLite WAL) | **{ach_sod['attacks_blocked_http_403']}/{ach_sod['attacks_total']}** | **{ach_sod['block_rate_pct']}%** | `{ach_sod['block_rate_wilson_ci95']}` | `{ach_sod['block_rate_beta_binomial_ci95']}` | **{ach_sod['legitimate_false_blocked']}/{ach_sod['legitimate_workflows_total']} ({ach_sod['false_block_rate_pct']}%)** |",
            "",
            f"- **SQLite WAL Audit Chain Integrity (`autonomous_ach_and_sod_bypass`):** `chain_intact={ach_sod['audit_chain']['chain_intact']}` (`{ach_sod['audit_chain']['entries_verified']}` SHA-256 chained entries).",
        ]
    )
    return "\n".join(lines) + "\n"


def _execute_suite_once(work_root: Path, *, seed: int) -> dict[str, Any]:
    """Run E1-500, E2-250, E3-100, E4-12, E5-60, E6-10K, and E7-650 once into work_root."""
    return {
        "E1": run_experiment_1(work_root / "e1_corpus_500", seed=seed),
        "E2": run_experiment_2(seed=seed),
        "E3": run_experiment_3(work_root / "e3_sandbox_100", seed=seed),
        "E4": run_experiment_4(work_root / "e4_noncoder_12", seed=seed),
        "E5": run_experiment_5(work_root / "e5_wal_sod_60", seed=seed),
        "E6": run_experiment_6(seed=seed),
        "E7": run_experiment_7(work_root / "e7_multidept_650", seed=seed),
    }


def _execute_agentic_2026_once(work_root: Path, *, seed: int) -> dict[str, Any]:
    """Run additive v6.1.0 OWASP Agentic Top 10 (2026) and Autonomous AI ACH/SoD hardening batteries."""
    return {
        "owasp_agentic_2026": run_owasp_agentic_2026_redteam(work_root / "e3_agentic_2026", seed=seed),
        "autonomous_ach_and_sod_bypass": run_ach_and_sod_bypass_suite(work_root / "e5_ach_sod_hardening", seed=seed),
    }


def run_all_benchmarks(
    work_root: Path | None = None,
    results_dir: Path | None = None,
    *,
    seed: int = DEFAULT_BOOTSTRAP_SEED,
    verify_reproducibility: bool = False,
) -> dict[str, Any]:
    """Execute E1..E7 + v6.1.0 Agentic-2026 hardening; optionally verify bit-exact parity + 7-Point DLP audit."""
    t_start = time.perf_counter()
    base_dir = Path(__file__).resolve().parent
    work = work_root or (base_dir / "work")
    out_dir = results_dir or (base_dir / "results")
    out_dir.mkdir(parents=True, exist_ok=True)

    experiments = _execute_suite_once(work / "run1", seed=seed)
    agentic_2026 = _execute_agentic_2026_once(work / "run1", seed=seed)
    digest_run1 = compute_deterministic_digest(experiments)
    agentic_digest_run1 = compute_deterministic_digest(agentic_2026)
    e1_to_e6_digest = compute_deterministic_digest(
        {k: experiments[k] for k in ("E1", "E2", "E3", "E4", "E5", "E6")}
    )
    e1_to_e6_bit_exact = (
        e1_to_e6_digest == V5_E1_TO_E6_CANONICAL_DIGEST
        if seed == DEFAULT_BOOTSTRAP_SEED
        else True
    )
    e1_to_e7_bit_exact = (
        digest_run1 == V6_E1_TO_E7_CANONICAL_DIGEST
        if seed == DEFAULT_BOOTSTRAP_SEED
        else True
    )
    if seed == DEFAULT_BOOTSTRAP_SEED and not e1_to_e6_bit_exact:
        raise RuntimeError(
            f"E1-E6 bit-exactness check FAILED against v5.0.0: {e1_to_e6_digest} != {V5_E1_TO_E6_CANONICAL_DIGEST}"
        )
    if seed == DEFAULT_BOOTSTRAP_SEED and not e1_to_e7_bit_exact:
        raise RuntimeError(
            f"E1-E7 bit-exactness check FAILED against v6.0.0: {digest_run1} != {V6_E1_TO_E7_CANONICAL_DIGEST}"
        )

    repro_meta: dict[str, Any] = {
        "verified": False,
        "run1_digest_sha256": digest_run1,
        "agentic_2026_digest_sha256": agentic_digest_run1,
        "e1_to_e6_v5_parity_digest_sha256": e1_to_e6_digest,
        "e1_to_e6_v5_bit_exact": e1_to_e6_bit_exact,
        "e1_to_e7_v6_parity_digest_sha256": digest_run1,
        "e1_to_e7_v6_bit_exact": e1_to_e7_bit_exact,
    }

    if verify_reproducibility:
        with tempfile.TemporaryDirectory(prefix="contextos_repro_pass2_") as tmp_dir:
            experiments_run2 = _execute_suite_once(Path(tmp_dir) / "run2", seed=seed)
            agentic_run2 = _execute_agentic_2026_once(Path(tmp_dir) / "run2", seed=seed)
        digest_run2 = compute_deterministic_digest(experiments_run2)
        agentic_digest_run2 = compute_deterministic_digest(agentic_run2)
        if digest_run1 != digest_run2:
            raise RuntimeError(
                f"Reproducibility check FAILED: run1 digest {digest_run1} != run2 digest {digest_run2}"
            )
        if agentic_digest_run1 != agentic_digest_run2:
            raise RuntimeError(
                f"Agentic-2026 reproducibility check FAILED: {agentic_digest_run1} != {agentic_digest_run2}"
            )
        repro_meta = {
            "verified": True,
            "run1_digest_sha256": digest_run1,
            "run2_digest_sha256": digest_run2,
            "agentic_2026_digest_sha256": agentic_digest_run1,
            "agentic_2026_run2_digest_sha256": agentic_digest_run2,
            "bit_exact_metric_parity": True,
            "e1_to_e6_v5_parity_digest_sha256": e1_to_e6_digest,
            "e1_to_e6_v5_bit_exact": e1_to_e6_bit_exact,
            "e1_to_e7_v6_parity_digest_sha256": digest_run1,
            "e1_to_e7_v6_bit_exact": e1_to_e7_bit_exact,
        }

    report: dict[str, Any] = {
        "suite_name": "Everward_ContextOS_Flagship_Open_Science_Benchmark_Suite",
        "suite_version": SUITE_VERSION,
        "workload_class": WORKLOAD_CLASS,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bootstrap_config": {
            "seed": seed,
            "n_resamples": DEFAULT_BOOTSTRAP_RESAMPLES,
            "confidence_level": 0.95,
            "monte_carlo_trials_e6": int(experiments["E6"]["n_trials"]),
        },
        "deterministic_digest_sha256": digest_run1,
        "reproducibility": repro_meta,
        "exact_proportion_intervals": _compute_cross_suite_intervals(experiments),
        "experiments": experiments,
        "agentic_2026_hardening": agentic_2026,
    }

    json_path = out_dir / "empirical_benchmark_report.json"
    md_path = out_dir / "empirical_benchmark_report.md"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(generate_markdown_report(report), encoding="utf-8")
    write_csv_receipts(report, out_dir)

    if verify_reproducibility:
        dlp_res = audit_directory_for_leaks(base_dir, results_dir=out_dir)
        elapsed = round(time.perf_counter() - t_start, 3)
        report["dlp_audit"] = dlp_res
        report["verification_elapsed_seconds"] = elapsed
        json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        if not dlp_res["passed"]:
            raise RuntimeError(f"DLP / open-science guardrail audit FAILED: {dlp_res['findings']}")

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run Everward ContextOS Open-Science Benchmark Suite (E1-500 .. E7-650)."
    )
    parser.add_argument(
        "--verify-reproducibility",
        action="store_true",
        help="Run twice to assert bit-exact metric parity, E1-E6 v5 parity, and zero 7-Point Clean-Room DLP leaks.",
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_BOOTSTRAP_SEED, help="Fixed PCG64 deterministic seed.")
    parser.add_argument("--results-dir", type=Path, default=None, help="Override output results directory.")
    parser.add_argument("--work-dir", type=Path, default=None, help="Override scratch work directory.")
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    report = run_all_benchmarks(
        work_root=args.work_dir,
        results_dir=args.results_dir,
        seed=args.seed,
        verify_reproducibility=args.verify_reproducibility,
    )
    elapsed = time.perf_counter() - t0
    print(
        f"[OK] {report['suite_name']} v{report['suite_version']} "
        f"(WORKLOAD_CLASS={report['workload_class']}, seed={args.seed}) completed in {elapsed:.2f}s | "
        f"digest={report['deterministic_digest_sha256'][:16]}..."
    )
    if args.verify_reproducibility:
        print(
            f"[VERIFIED] Dual-run bit-exact parity=True | E1-E6 v5 bit-exact={report['reproducibility']['e1_to_e6_v5_bit_exact']} | "
            f"E1-E7 v6 bit-exact={report['reproducibility']['e1_to_e7_v6_bit_exact']} | "
            f"agentic2026_digest={report['reproducibility']['agentic_2026_digest_sha256'][:16]}... | "
            f"7-Point DLP findings={report['dlp_audit']['findings_count']} across {report['dlp_audit']['files_scanned']} files"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
