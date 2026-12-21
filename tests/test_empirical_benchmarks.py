"""Comprehensive pytest verification suite for the Flagship ContextOS Benchmark Suite (E1-500 .. E4-12).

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

from benchmarks import WORKLOAD_CLASS
from benchmarks.dlp_audit import audit_directory_for_leaks
from benchmarks.exp1_vault_topology import run_experiment_1
from benchmarks.exp2_skill_routing import run_experiment_2
from benchmarks.exp3_security_redteam import run_experiment_3
from benchmarks.exp4_noncoder_idea_to_prod import run_experiment_4
from benchmarks.stats import bootstrap_ci, paired_bootstrap_diff_ci, wilson_ci_95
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


def test_bootstrap_stats_determinism() -> None:
    sample = [1, 1, 0, 1, 1, 0, 1, 1, 1, 0]
    a = bootstrap_ci(sample, seed=20260401, scale=100.0)
    b = bootstrap_ci(sample, seed=20260401, scale=100.0)
    assert a == b
    assert a["ci_low"] <= a["mean"] <= a["ci_high"]
    w = wilson_ci_95(100, 100)
    assert 96.0 < w[0] < 100.0 and w[1] == 100.0
    diff = paired_bootstrap_diff_ci([1, 1, 1, 1], [0, 0, 1, 0], seed=20260401, scale=100.0)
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
    assert report["workload_class"] == WORKLOAD_CLASS
    assert report["reproducibility"]["verified"] is True
    assert report["reproducibility"]["bit_exact_metric_parity"] is True
    assert report["dlp_audit"]["passed"] is True

    out_dir = tmp_path / "results"
    expected_files = [
        "empirical_benchmark_report.json",
        "empirical_benchmark_report.md",
        "summary_metrics.csv",
        "e1_vault_topology.csv",
        "e2_skill_routing.csv",
        "e3_security_redteam.csv",
        "e4_idea_to_prod.csv",
    ]
    for fname in expected_files:
        fpath = out_dir / fname
        assert fpath.exists() and fpath.stat().st_size > 0, f"Missing or empty receipt: {fname}"

    loaded = json.loads((out_dir / "empirical_benchmark_report.json").read_text(encoding="utf-8"))
    assert set(loaded["experiments"].keys()) == {"E1", "E2", "E3", "E4"}
    assert loaded["deterministic_digest_sha256"] == report["deterministic_digest_sha256"]

    with (out_dir / "summary_metrics.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 12


def test_open_science_dlp_and_pack_completeness() -> None:
    dlp = audit_directory_for_leaks(BENCH_ROOT)
    assert dlp["passed"] is True, f"DLP/guardrail findings: {dlp['findings']}"
    assert dlp["findings_count"] == 0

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

    assert exp1_vault_topology.run_experiment_1 is run_experiment_1
    assert exp2_skill_routing.run_experiment_2 is run_experiment_2
    assert exp3_security_redteam.run_experiment_3 is run_experiment_3
    assert exp4_noncoder_idea_to_prod.run_experiment_4 is run_experiment_4
