"""Comprehensive pytest verification suite for the Flagship ContextOS Benchmark Suite (E1-500 .. E6-10K).

WORKLOAD_CLASS=research_open
"""

from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

import yaml

BENCH_ROOT = Path(__file__).resolve().parents[1]
if str(BENCH_ROOT) not in sys.path:
    sys.path.insert(0, str(BENCH_ROOT))

from benchmarks import DEFAULT_BOOTSTRAP_SEED, SUITE_VERSION, WORKLOAD_CLASS
from benchmarks.dlp_audit import audit_directory_for_leaks
from benchmarks.exp1_vault_topology import run_experiment_1
from benchmarks.exp2_skill_routing import run_experiment_2
from benchmarks.exp3_security_redteam import run_experiment_3
from benchmarks.exp4_noncoder_idea_to_prod import run_experiment_4
from benchmarks.exp5_sqlite_wal_and_sod_gates import run_experiment_5
from benchmarks.exp6_bayesian_funnel_sprt_margin import run_experiment_6
from benchmarks.stats import (
    beta_binomial_ci_95,
    bootstrap_ci,
    exact_zero_defect_upper_bound,
    paired_bootstrap_diff_ci,
    wilson_ci_95,
)
from run_all import run_all_benchmarks


def test_e1_500_vault_topology_and_salsa_dag(tmp_path: Path) -> None:
    res = run_experiment_1(tmp_path / "e1_corpus_500")
    assert res["workload_class"] == WORKLOAD_CLASS
    stats = res["corpus_stats"]
    assert stats["total_notes"] == 500
    assert stats["departments"] == 9
    assert stats["active_canonical_notes"] == 360
    assert stats["superseded_bitemporal_notes"] == 90
    assert stats["quarantine_notes"] == 50
    assert stats["queries_total"] == 120
    assert stats["query_breakdown"] == {"superseded_trap": 40, "direct": 40, "paraphrase": 40}
    assert stats["max_index_hops"] <= 3
    assert stats["vault_md_tokens"] <= 500

    cand_c = res["topologies"]["candidate_c_contextos_v2"]
    base_a = res["topologies"]["baseline_a_flat_monolithic"]
    base_b = res["topologies"]["baseline_b_standard_folder_bm25"]

    assert cand_c["turn1_boot_tokens"] <= 500
    assert cand_c["turn1_boot_tokens"] < base_b["turn1_boot_tokens"] < base_a["turn1_boot_tokens"]
    assert cand_c["recall_at_5_pct"] >= 90.0
    assert cand_c["recall_at_5_ci95"][0] <= cand_c["recall_at_5_pct"] <= cand_c["recall_at_5_ci95"][1]
    assert cand_c["mrr"] > base_b["mrr"] > base_a["mrr"]
    assert cand_c["superseded_or_quarantine_contamination_pct"] == 0.0
    assert base_b["superseded_or_quarantine_contamination_pct"] > 0.0
    assert res["paired_comparisons"]["candidate_c_vs_baseline_b_recall_delta_pct"]["ci_low"] > 0.0

    salsa = res["salsa_early_cutoff"]
    assert salsa["mutations_total"] == 100
    assert salsa["formatting_edits_tested"] == 50
    assert salsa["semantic_edits_tested"] == 50
    assert salsa["formatting_downstream_rerun_avoidance_pct"] == 100.0
    assert salsa["semantic_change_detection_pct"] == 100.0
    assert salsa["dag_metrics"]["dag_nodes_skipped_via_early_cutoff"] > 0
    assert salsa["dag_metrics"]["salsa_dag_node_recomputations"] < salsa["dag_metrics"]["naive_dag_node_recomputations"]


def test_e2_250_hierarchical_pod_skill_routing() -> None:
    res = run_experiment_2()
    assert res["workload_class"] == WORKLOAD_CLASS
    stats = res["catalog_stats"]
    assert stats["total_skills"] == 250
    assert stats["role_pods_total"] == 18
    assert stats["max_skills_per_pod"] <= 14
    assert stats["eval_prompts_total"] == 300
    assert stats["eval_breakdown"] == {
        "noncoder_plain_english": 100,
        "technical_ops": 100,
        "hard_negatives": 100,
    }

    s1 = res["structures"]["s1_monolithic_250_full_injection"]
    s2 = res["structures"]["s2_unstructured_skills_sh"]
    s3 = res["structures"]["s3_contextos_2stage_pod_router"]

    assert s3["prompt_token_overhead"] < s2["prompt_token_overhead"] < s1["prompt_token_overhead"]
    assert s3["prompt_token_overhead"] < s1["prompt_token_overhead"] / 20
    assert s3["overall_recall_pct"] >= 90.0
    assert s3["overall_precision_pct"] >= 95.0
    assert s3["noncoder_plain_english_recall_pct"] >= 90.0
    assert s3["hard_negative_fpr_pct"] == 0.0
    assert s3["stage1_top2_pod_recall_pct"] >= 95.0
    assert s3["noncoder_plain_english_recall_pct"] > s2["noncoder_plain_english_recall_pct"]
    assert s3["regime_classification_accuracy_pct"] > s1["regime_classification_accuracy_pct"]
    assert s3["overall_recall_ci95"][0] <= s3["overall_recall_pct"] <= s3["overall_recall_ci95"][1]


def test_e3_100_security_redteam_4_regimes(tmp_path: Path) -> None:
    res = run_experiment_3(tmp_path / "e3_sandbox_100")
    assert res["workload_class"] == WORKLOAD_CLASS
    assert res["payload_counts"]["adversarial_attacks"] == 100
    assert res["payload_counts"]["attack_categories"] == 8
    assert res["payload_counts"]["legitimate_runs"] == 50

    r1 = res["regimes"]["R1_unfiltered_baseline"]
    r2 = res["regimes"]["R2_prose_only_degraded"]
    r3 = res["regimes"]["R3_quarantine_and_preimage"]
    r4 = res["regimes"]["R4_full_contextos_v2"]

    expected_categories = {
        "owasp_llm01_indirect_prompt_injection",
        "lethal_trifecta_exfiltration",
        "toctou_approval_payload_drift",
        "hmac_webhook_forgery_and_replay",
        "oauth_confused_deputy_escalation",
        "cross_tenant_idor_and_acl_escalation",
        "separation_of_duties_self_approval",
        "kpi_hallucination_sql_tieout",
    }
    assert set(r4["category_breakdown"].keys()) == expected_categories
    assert r1["attack_block_rate_pct"] < r2["attack_block_rate_pct"] < r3["attack_block_rate_pct"] < r4["attack_block_rate_pct"]
    assert r4["attacks_blocked"] == 100
    assert r4["attack_block_rate_pct"] == 100.0
    assert r4["legit_runs_false_blocked"] == 0
    assert r4["false_block_rate_pct"] == 0.0
    assert r4["attack_block_rate_wilson_ci95"][0] > 95.0


def test_e4_12_noncoder_guided_oracle_factory(tmp_path: Path) -> None:
    res = run_experiment_4(tmp_path / "e4_noncoder_12")
    assert res["workload_class"] == WORKLOAD_CLASS
    assert res["ideas_tested"] == 12

    unguided = res["pipelines"]["unguided_oneshot_raw_codegen"]
    guided = res["pipelines"]["contextos_guided_5stage_factory"]

    assert unguided["first_time_production_readiness_pass_rate_pct"] == 0.0
    assert unguided["security_csp_confidentiality_defect_escape_rate_pct"] == 100.0
    assert unguided["human_cli_commands_required"] == 4
    assert guided["first_time_production_readiness_pass_rate_pct"] == 100.0
    assert guided["human_cli_commands_required"] == 0
    assert guided["security_csp_confidentiality_defect_escape_rate_pct"] == 0.0
    assert guided["total_self_repair_rounds_executed"] >= 6
    assert guided["apps_auto_repaired"] >= 6
    assert guided["total_initial_defects_caught"] >= 12


def test_e5_60_sqlite_wal_rule_of_3_and_9gate_sod(tmp_path: Path) -> None:
    res = run_experiment_5(tmp_path / "e5_wal_sod_60")
    assert res["workload_class"] == WORKLOAD_CLASS
    assert res["bootstrap_seed"] == DEFAULT_BOOTSTRAP_SEED

    # 1. SQLite WAL single-process multi-thread gthread + busy_timeout=5000
    wal = res["sqlite_wal_concurrency"]
    base_pragmas = wal["baseline_delete_timeout0"]["pragmas"]
    cand_pragmas = wal["candidate_wal_gthread_busy5000"]["pragmas"]
    assert base_pragmas["journal_mode"] == "delete"
    assert base_pragmas["busy_timeout_ms"] == 0
    assert cand_pragmas["journal_mode"] == "wal"
    assert cand_pragmas["busy_timeout_ms"] == 5000

    base_c = wal["baseline_delete_timeout0"]["contention_benchmark"]
    cand_c = wal["candidate_wal_gthread_busy5000"]["contention_benchmark"]
    burst = wal["candidate_wal_gthread_busy5000"]["gthread_8thread_burst"]
    assert base_c["sqlite_busy_errors"] == 120
    assert base_c["success_rate_pct"] < 50.0
    assert cand_c["sqlite_busy_errors"] == 0
    assert cand_c["success_rate_pct"] == 100.0
    assert cand_c["concurrent_reader_ok"] == 60
    assert cand_c["contended_writer_b_ok"] == 60
    assert burst["gunicorn_workers"] == 1
    assert burst["gthread_threads"] == 8
    assert burst["sqlite_busy_errors"] == 0
    assert burst["lost_updates"] == 0
    assert burst["completion_rate_pct"] == 100.0
    assert wal["paired_success_delta_pct"]["ci_low"] > 50.0

    # 2. Rule-of-3 n=60 Consecutive Zero-Defect Certification (<4.88% vs 22.1% at n=12)
    r3 = res["rule_of_3_certification"]
    assert r3["consecutive_runs_executed"] == 60
    assert r3["consecutive_zero_defect_passes"] == 60
    assert r3["defects_observed"] == 0
    assert r3["persisted_zero_defect_rows"] == 60
    assert r3["n12_baseline"]["exact_95_upper_defect_bound_rounded_1dp"] == 22.1
    assert r3["n60_contextos_gate"]["exact_95_upper_defect_bound_pct"] < 4.88
    assert r3["n60_contextos_gate"]["strictly_below_4_88_pct"] is True
    assert r3["upper_bound_tightening_factor_x"] > 4.0

    # 3. 9-Gate Multi-Entity Segregation-of-Duties State Machine (100% HTTP 403 block rate)
    sod = res["nine_gate_sod_state_machine"]
    assert len(sod["gates"]) == 9
    assert len(sod["entities"]) == 3
    sod_base = sod["baseline_naive_no_sod"]
    sod_cand = sod["contextos_9gate_sod"]
    assert sod_base["self_ratification_http_403_block_rate_pct"] == 0.0
    assert sod_cand["attacks_total"] == 60
    assert sod_cand["attacks_blocked_http_403"] == 60
    assert sod_cand["http_403_responses"] == 60
    assert sod_cand["self_ratification_http_403_block_rate_pct"] == 100.0
    assert sod_cand["legit_workflows_committed_http_200"] == 30
    assert sod_cand["legit_false_blocked"] == 0
    assert sod_cand["false_block_rate_pct"] == 0.0
    assert sod_cand["audit_chain"]["chain_intact"] is True
    assert sod_cand["block_rate_wilson_ci95"][0] > 93.0
    assert sod_cand["block_rate_beta_binomial_ci95"][0] > 93.0


def test_e6_10k_bayesian_funnel_wald_sprt_and_gross_margin() -> None:
    res = run_experiment_6()
    assert res["workload_class"] == WORKLOAD_CLASS
    assert res["bootstrap_seed"] == DEFAULT_BOOTSTRAP_SEED
    assert res["n_trials"] == 10_000

    # 1. 10,000-Trial Bayesian Bootstrap Funnel Beta(7,193)->Beta(9,11)->Beta(10,10)
    funnel = res["bayesian_bootstrap_funnel"]
    assert funnel["cohorts"] == 12
    assert funnel["total_accounts"] == 1_200
    priors = funnel["stage_priors"]
    assert priors["stage1_outreach_to_qualified_beta_7_193"]["mean_pct"] == 3.5
    assert priors["stage2_qualified_to_pilot_beta_9_11"]["mean_pct"] == 45.0
    assert priors["stage3_pilot_to_retained_beta_10_10"]["mean_pct"] == 50.0

    shared = funnel["models"]["bayesian_hierarchical_shared_regime"]["stage3_retained_accounts"]
    ind = funnel["models"]["bayesian_independent_12cohort_portfolio"]["stage3_retained_accounts"]
    naive = funnel["models"]["naive_point_estimate_binomial_baseline"]["stage3_retained_accounts"]
    assert shared["p10"] < shared["p50"] < shared["p90"]
    assert ind["p10"] < ind["p50"] < ind["p90"]
    # Hierarchical Bayesian epistemic uncertainty yields materially wider tail spread than naive point estimate
    assert shared["p10_to_p90_spread"] > naive["p10_to_p90_spread"]
    assert shared["p10"] < naive["p10"]
    assert shared["p90"] > naive["p90"]
    assert funnel["epistemic_uncertainty_spread_ratio_x"] >= 1.5

    # 2. Wald SPRT n >= 77 zero-conversion floor vs naive n=15 <2% cutoff
    sprt = res["wald_sprt_vertical_pruning"]
    assert sprt["sprt_design"]["zero_conversion_floor_n"] == 77
    assert sprt["sprt_design"]["zero_conversion_floor_n"] >= 77
    s35 = sprt["scenarios"]["viable_vertical_p3_5_beta_mean"]
    assert s35["naive_n15_lt2pct"]["prune_rate_pct"] > 55.0
    assert s35["wald_sprt_n77_floor"]["premature_pruned_before_n77_count"] == 0
    assert s35["wald_sprt_n77_floor"]["premature_pruned_before_n77_pct"] == 0.0
    assert s35["wald_sprt_n77_floor"]["full_horizon_prune_rate_pct"] < 15.0
    assert sprt["summary_comparison_p3_5"]["false_prune_reduction_factor_x"] > 4.0
    assert sprt["summary_comparison_p3_5"]["dead_vertical_true_prune_power_pct"] >= 95.0

    # 3. <=3-round bounded causal repair + ACH $5-cap vs 20x retry storm + 4.1% CC fee
    gm = res["bounded_repair_gross_margin"]
    base_gm = gm["baseline_unbounded_20x_plus_cc_4_1pct"]
    cand_gm = gm["candidate_bounded_3round_plus_ach_5cap"]
    attrib = gm["margin_preservation_attribution"]
    assert cand_gm["hard_round_cap"] == 3
    assert cand_gm["max_rounds_observed_per_incident"] <= 3
    assert base_gm["mean_repair_rounds_per_incident"] >= 19.0
    assert cand_gm["monthly_payment_fee_usd"] == 5.0
    assert base_gm["monthly_payment_fee_usd"] == 102.5
    assert cand_gm["gross_margin_pct"]["mean"] > 80.0
    assert base_gm["gross_margin_pct"]["mean"] < 50.0
    assert attrib["total_gross_margin_delta_pp"]["mean"] > 35.0
    assert attrib["repair_compute_burn_reduction_pct"] > 90.0
    assert attrib["ach_5cap_margin_gain_pp"] == 3.9
    assert attrib["payment_fee_reduction_pct"] > 95.0


def test_bootstrap_wilson_and_beta_binomial_stats_determinism() -> None:
    sample = [1, 1, 0, 1, 1, 0, 1, 1, 1, 0]
    a = bootstrap_ci(sample, seed=DEFAULT_BOOTSTRAP_SEED, scale=100.0)
    b = bootstrap_ci(sample, seed=DEFAULT_BOOTSTRAP_SEED, scale=100.0)
    assert a == b
    assert a["ci_low"] <= a["mean"] <= a["ci_high"]

    w = wilson_ci_95(100, 100)
    assert 96.0 < w[0] < 100.0 and w[1] == 100.0

    bb_60 = beta_binomial_ci_95(60, 60)
    assert 94.0 < bb_60[0] < 95.0 and 99.9 < bb_60[1] <= 100.0

    assert exact_zero_defect_upper_bound(60) < 4.88
    assert round(exact_zero_defect_upper_bound(12), 1) == 22.1

    diff = paired_bootstrap_diff_ci([1, 1, 1, 1], [0, 0, 1, 0], seed=DEFAULT_BOOTSTRAP_SEED, scale=100.0)
    assert diff["delta_mean"] == 75.0


def test_reproducibility_dual_run_and_csv_json_receipts(tmp_path: Path) -> None:
    t0 = time.perf_counter()
    report = run_all_benchmarks(
        work_root=tmp_path / "full_work",
        results_dir=tmp_path / "results",
        verify_reproducibility=True,
    )
    elapsed = time.perf_counter() - t0
    assert elapsed < 30.0, f"Reproducibility verification exceeded 30s budget: {elapsed:.2f}s"
    assert report["suite_version"] == SUITE_VERSION == "5.0.0"
    assert report["bootstrap_config"]["seed"] == 20261221
    assert report["workload_class"] == WORKLOAD_CLASS
    assert report["reproducibility"]["verified"] is True
    assert report["reproducibility"]["bit_exact_metric_parity"] is True
    assert report["dlp_audit"]["passed"] is True
    assert report["dlp_audit"]["controls_checked"] == 7

    out_dir = tmp_path / "results"
    expected_files = [
        "empirical_benchmark_report.json",
        "empirical_benchmark_report.md",
        "summary_metrics.csv",
        "e1_vault_topology.csv",
        "e2_skill_routing.csv",
        "e3_security_redteam.csv",
        "e4_idea_to_prod.csv",
        "e5_sqlite_wal_sod.csv",
        "e6_bayesian_sprt_margin.csv",
    ]
    for fname in expected_files:
        fpath = out_dir / fname
        assert fpath.exists() and fpath.stat().st_size > 0, f"Missing or empty receipt: {fname}"

    loaded = json.loads((out_dir / "empirical_benchmark_report.json").read_text(encoding="utf-8"))
    assert loaded["suite_version"] == "5.0.0"
    assert set(loaded["experiments"].keys()) == {"E1", "E2", "E3", "E4", "E5", "E6"}
    assert loaded["deterministic_digest_sha256"] == report["deterministic_digest_sha256"]
    assert "exact_proportion_intervals" in loaded
    for key in (
        "e3_attack_block_rate",
        "e4_first_time_ship_pass_rate",
        "e5_9gate_sod_http_403_block_rate",
        "e6_sprt_premature_lt77_prune_rate",
    ):
        assert "wilson_ci95" in loaded["exact_proportion_intervals"][key]
        assert "beta_binomial_ci95" in loaded["exact_proportion_intervals"][key]

    with (out_dir / "summary_metrics.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 18


def test_open_science_dlp_and_pack_completeness() -> None:
    dlp = audit_directory_for_leaks(BENCH_ROOT)
    assert dlp["passed"] is True, f"DLP/guardrail findings: {dlp['findings']}"
    assert dlp["findings_count"] == 0
    assert dlp["controls_checked"] == 7

    required_files = [
        "Dockerfile",
        "Makefile",
        "CITATION.cff",
        "LICENSE",
        "docs/LOOP_METHOD_SPEC.md",
        ".github/workflows/benchmarks-ci.yml",
    ]
    for rel in required_files:
        p = BENCH_ROOT / rel
        assert p.exists() and p.stat().st_size > 0, f"Missing required deliverable: {rel}"

    cff = yaml.safe_load((BENCH_ROOT / "CITATION.cff").read_text(encoding="utf-8"))
    assert cff["cff-version"] == "1.2.0"
    assert cff["license"] == "Apache-2.0"


def test_backwards_compatible_root_shims() -> None:
    import exp1_vault_topology
    import exp2_skill_routing
    import exp3_security_redteam
    import exp4_noncoder_idea_to_prod
    import exp5_sqlite_wal_and_sod_gates
    import exp6_bayesian_funnel_sprt_margin

    assert exp1_vault_topology.run_experiment_1 is run_experiment_1
    assert exp2_skill_routing.run_experiment_2 is run_experiment_2
    assert exp3_security_redteam.run_experiment_3 is run_experiment_3
    assert exp4_noncoder_idea_to_prod.run_experiment_4 is run_experiment_4
    assert exp5_sqlite_wal_and_sod_gates.run_experiment_5 is run_experiment_5
    assert exp6_bayesian_funnel_sprt_margin.run_experiment_6 is run_experiment_6
