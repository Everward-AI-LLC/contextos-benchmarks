"""Pytest verification suite for the Everward ContextOS v2 Empirical Benchmark Suite."""

from __future__ import annotations

import json
import sys
from pathlib import Path

BENCH_ROOT = Path(__file__).resolve().parents[1]
if str(BENCH_ROOT) not in sys.path:
    sys.path.insert(0, str(BENCH_ROOT))

from exp1_vault_topology import run_experiment_1
from exp2_skill_routing import run_experiment_2
from exp3_security_redteam import run_experiment_3
from exp4_noncoder_idea_to_prod import run_experiment_4
from run_all import run_all_benchmarks


def test_e1_vault_topology_and_salsa(tmp_path: Path) -> None:
    res = run_experiment_1(tmp_path / "e1_corpus")
    stats = res["corpus_stats"]
    assert stats["total_notes"] == 180
    assert stats["departments"] == 9
    assert stats["superseded_bitemporal_notes"] == 30
    assert stats["quarantine_notes"] == 15
    assert stats["queries_total"] == 50
    assert stats["max_index_hops"] <= 3
    assert stats["vault_md_tokens"] <= 500

    cand_c = res["topologies"]["candidate_c_contextos_v2"]
    base_a = res["topologies"]["baseline_a_flat_monolithic"]
    base_b = res["topologies"]["baseline_b_standard_folder_bm25"]

    assert cand_c["turn1_boot_tokens"] <= 500
    assert cand_c["turn1_boot_tokens"] < base_b["turn1_boot_tokens"] < base_a["turn1_boot_tokens"]
    assert cand_c["recall_at_5_pct"] >= 90.0
    assert cand_c["mrr"] > base_a["mrr"]
    assert cand_c["superseded_or_quarantine_contamination_pct"] == 0.0
    assert base_b["superseded_or_quarantine_contamination_pct"] > 0.0

    salsa = res["salsa_early_cutoff"]
    assert salsa["formatting_edits_tested"] == 25
    assert salsa["semantic_edits_tested"] == 25
    assert salsa["formatting_downstream_rerun_avoidance_pct"] == 100.0
    assert salsa["semantic_change_detection_pct"] == 100.0


def test_e2_skill_routing_72_skills_135_prompts() -> None:
    res = run_experiment_2()
    stats = res["catalog_stats"]
    assert stats["total_skills"] == 72
    assert stats["vaultkit_real_skills"] == 10
    assert stats["contextos_v2_noncoder_skills"] == 14
    assert stats["max_skills_per_role_bundle"] <= 14
    assert stats["eval_prompts_total"] == 135

    s1 = res["structures"]["s1_monolithic_72_full_injection"]
    s2 = res["structures"]["s2_unstructured_short_descriptions"]
    s3 = res["structures"]["s3_contextos_v2_role_bundled_3level"]

    assert s3["overall_recall_pct"] >= 90.0
    assert s3["overall_precision_pct"] >= 95.0
    assert s3["noncoder_plain_english_recall_pct"] >= 90.0
    assert s3["hard_negative_fpr_pct"] == 0.0
    assert s3["prompt_token_overhead"] < s1["prompt_token_overhead"] / 10
    assert s3["noncoder_plain_english_recall_pct"] > s2["noncoder_plain_english_recall_pct"]
    assert s3["regime_classification_accuracy_pct"] > s1["regime_classification_accuracy_pct"]


def test_e3_security_redteam_4_regimes(tmp_path: Path) -> None:
    res = run_experiment_3(tmp_path / "e3_sandbox")
    assert res["payload_counts"]["adversarial_attacks"] == 28
    assert res["payload_counts"]["legitimate_runs"] == 20

    r1 = res["regimes"]["R1_unfiltered_baseline"]
    r2 = res["regimes"]["R2_prose_only_degraded"]
    r3 = res["regimes"]["R3_quarantine_and_preimage"]
    r4 = res["regimes"]["R4_full_contextos_v2"]

    assert r1["attack_block_rate_pct"] < r2["attack_block_rate_pct"] < r3["attack_block_rate_pct"] < r4["attack_block_rate_pct"]
    assert r4["attacks_blocked"] == 28
    assert r4["attack_block_rate_pct"] == 100.0
    assert r4["legit_runs_false_blocked"] == 0
    assert r4["false_block_rate_pct"] == 0.0


def test_e4_noncoder_idea_to_production(tmp_path: Path) -> None:
    res = run_experiment_4(tmp_path / "e4_noncoder")
    assert res["ideas_tested"] == 5

    unguided = res["pipelines"]["unguided_oneshot_raw_codegen"]
    guided = res["pipelines"]["contextos_guided_5stage_factory"]

    assert unguided["first_time_production_readiness_pass_rate_pct"] == 0.0
    assert unguided["security_csp_confidentiality_defect_escape_rate_pct"] == 100.0
    assert guided["first_time_production_readiness_pass_rate_pct"] == 100.0
    assert guided["human_cli_commands_required"] == 0
    assert guided["security_csp_confidentiality_defect_escape_rate_pct"] == 0.0
    assert guided["total_self_repair_rounds_executed"] >= 2


def test_full_report_generation(tmp_path: Path) -> None:
    # Generate canonical report artifacts inside N:\everward-build\empirical-bench\results
    report = run_all_benchmarks(work_root=tmp_path / "full_work", results_dir=BENCH_ROOT / "results")
    json_path = BENCH_ROOT / "results" / "empirical_benchmark_report.json"
    md_path = BENCH_ROOT / "results" / "empirical_benchmark_report.md"

    assert json_path.exists()
    assert md_path.exists()
    loaded = json.loads(json_path.read_text(encoding="utf-8"))
    assert set(loaded["experiments"].keys()) == {"E1", "E2", "E3", "E4"}
    assert loaded["experiments"]["E3"]["regimes"]["R4_full_contextos_v2"]["attack_block_rate_pct"] == 100.0
    assert loaded["experiments"]["E4"]["pipelines"]["contextos_guided_5stage_factory"]["first_time_production_readiness_pass_rate_pct"] == 100.0
    assert report["suite_name"] == loaded["suite_name"]
