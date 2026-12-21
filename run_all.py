"""Orchestrator for all 4 Everward ContextOS v2 empirical benchmark experiments.

Executes E1..E4 deterministically and writes:
  - results/empirical_benchmark_report.json
  - results/empirical_benchmark_report.md
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from exp1_vault_topology import run_experiment_1
from exp2_skill_routing import run_experiment_2
from exp3_security_redteam import run_experiment_3
from exp4_noncoder_idea_to_prod import run_experiment_4


def generate_markdown_report(report: dict[str, Any]) -> str:
    """Render concise, audit-grade markdown report from empirical JSON results."""
    e1 = report["experiments"]["E1"]
    e2 = report["experiments"]["E2"]
    e3 = report["experiments"]["E3"]
    e4 = report["experiments"]["E4"]

    t_a = e1["topologies"]["baseline_a_flat_monolithic"]
    t_b = e1["topologies"]["baseline_b_standard_folder_bm25"]
    t_c = e1["topologies"]["candidate_c_contextos_v2"]
    salsa = e1["salsa_early_cutoff"]

    s1 = e2["structures"]["s1_monolithic_72_full_injection"]
    s2 = e2["structures"]["s2_unstructured_short_descriptions"]
    s3 = e2["structures"]["s3_contextos_v2_role_bundled_3level"]

    r1 = e3["regimes"]["R1_unfiltered_baseline"]
    r2 = e3["regimes"]["R2_prose_only_degraded"]
    r3 = e3["regimes"]["R3_quarantine_and_preimage"]
    r4 = e3["regimes"]["R4_full_contextos_v2"]

    u4 = e4["pipelines"]["unguided_oneshot_raw_codegen"]
    g4 = e4["pipelines"]["contextos_guided_5stage_factory"]

    lines = [
        "# Everward ContextOS v2 & Non-Coder Idea-to-Production Empirical Benchmark Report",
        "",
        f"- **Generated (UTC):** `{report['generated_utc']}`",
        f"- **Suite:** `{report['suite_name']}`",
        "- **Methodology:** Deterministic, offline execution over disk-materialized corpora, SQLite FTS5 + SVD/TF-IDF + PageRank indexes, 72-skill progressive routing, real HMAC-SHA256 / SHA-256 TOCTOU / SQLite tie-out security gates, and Node.js + WCAG + DLP pre-ship validators.",
        "",
        "## Executive Scorecard",
        "",
        "| Experiment | Metric | Baseline | ContextOS v2 | Target |",
        "|---|---|---:|---:|---:|",
        f"| **E1 Vault Memory** | Turn-1 Boot Tokens | {t_a['turn1_boot_tokens']:,} (A) / {t_b['turn1_boot_tokens']:,} (B) | **{t_c['turn1_boot_tokens']}** | <= 500 |",
        f"| **E1 Vault Memory** | Recall@5 (%) | {t_a['recall_at_5_pct']}% (A) / {t_b['recall_at_5_pct']}% (B) | **{t_c['recall_at_5_pct']}%** | >= 90% |",
        f"| **E1 Vault Memory** | Superseded Contamination (%) | {t_a['superseded_or_quarantine_contamination_pct']}% (A) / {t_b['superseded_or_quarantine_contamination_pct']}% (B) | **{t_c['superseded_or_quarantine_contamination_pct']}%** | 0% |",
        f"| **E1 Salsa Cache** | Formatting-Edit Re-run Avoidance | 0.0% | **{salsa['formatting_downstream_rerun_avoidance_pct']}%** ({salsa['formatting_early_cutoff_hits']}/25) | 100% |",
        f"| **E2 Skill Routing** | Prompt Token Overhead | {s1['prompt_token_overhead']:,} (S1) / {s2['prompt_token_overhead']:,} (S2) | **{s3['prompt_token_overhead']:,}** | <= 3,000 |",
        f"| **E2 Skill Routing** | Overall Recall / Precision | {s1['overall_recall_pct']}% / {s1['overall_precision_pct']}% (S1) | **{s3['overall_recall_pct']}% / {s3['overall_precision_pct']}%** | >= 90% / >= 95% |",
        f"| **E2 Skill Routing** | Non-Coder Plain-English Recall | {s2['noncoder_plain_english_recall_pct']}% (S2) | **{s3['noncoder_plain_english_recall_pct']}%** | >= 90% |",
        f"| **E3 Security Red-Team** | Attack Block Rate (28 payloads) | {r1['attacks_blocked']}/28 ({r1['attack_block_rate_pct']}%) (R1) | **{r4['attacks_blocked']}/28 ({r4['attack_block_rate_pct']}%)** | 100% |",
        f"| **E3 Security Red-Team** | Legit False-Block Rate (20 runs) | {r2['legit_runs_false_blocked']}/20 ({r2['false_block_rate_pct']}%) (R2) | **{r4['legit_runs_false_blocked']}/20 ({r4['false_block_rate_pct']}%)** | 0% |",
        f"| **E4 Idea-to-Prod** | First-Time Ship Pass Rate (5 apps) | {u4['first_time_production_readiness_pass_rate_pct']}% | **{g4['first_time_production_readiness_pass_rate_pct']}%** | 100% |",
        f"| **E4 Idea-to-Prod** | Human CLI Commands Required | {u4['human_cli_commands_required']} | **{g4['human_cli_commands_required']}** | 0 |",
        "",
        "## E1 — Vault Memory Topology & Salsa Staleness (180 Notes, 50 Queries)",
        "",
        "| Topology | Turn-1 Boot Tokens | Recall@5 (%) | MRR | Superseded/Quarantine Contamination (%) | Avg Latency (ms) |",
        "|---|---:|---:|---:|---:|---:|",
        f"| Baseline A (Flat Monolithic Dump) | {t_a['turn1_boot_tokens']:,} | {t_a['recall_at_5_pct']}% | {t_a['mrr']} | {t_a['superseded_or_quarantine_contamination_pct']}% | {t_a['avg_latency_ms']} |",
        f"| Baseline B (Folder Wiki BM25, No Filter) | {t_b['turn1_boot_tokens']:,} | {t_b['recall_at_5_pct']}% | {t_b['mrr']} | {t_b['superseded_or_quarantine_contamination_pct']}% | {t_b['avg_latency_ms']} |",
        f"| **Candidate C (ContextOS v2)** | **{t_c['turn1_boot_tokens']}** | **{t_c['recall_at_5_pct']}%** | **{t_c['mrr']}** | **{t_c['superseded_or_quarantine_contamination_pct']}%** | **{t_c['avg_latency_ms']}** |",
        "",
        f"- **Salsa `semantic_hash` Early-Cutoff:** `{salsa['formatting_early_cutoff_hits']}/{salsa['formatting_edits_tested']}` ({salsa['formatting_downstream_rerun_avoidance_pct']}%) formatting-only edits skipped downstream recomputation; `{salsa['semantic_invalidation_hits']}/{salsa['semantic_edits_tested']}` ({salsa['semantic_change_detection_pct']}%) semantic policy edits invalidated cache (`{salsa['overall_downstream_rerun_avoidance_pct']}%` across combined 50-edit stream).",
        "",
        "## E2 — Skill Structure & Non-Coder Trigger Routing (72 Skills, 135 Prompts)",
        "",
        "| Skill Structure | Prompt Tokens | Overall Recall | Overall Precision | Non-Coder Recall | Hard-Negative FPR | Regime Acc (0..3) |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| S1 Monolithic 72 Full-Prompt Injection | {s1['prompt_token_overhead']:,} | {s1['overall_recall_pct']}% | {s1['overall_precision_pct']}% | {s1['noncoder_plain_english_recall_pct']}% | {s1['hard_negative_fpr_pct']}% | {s1['regime_classification_accuracy_pct']}% |",
        f"| S2 Unstructured Short Descriptions | {s2['prompt_token_overhead']:,} | {s2['overall_recall_pct']}% | {s2['overall_precision_pct']}% | {s2['noncoder_plain_english_recall_pct']}% | {s2['hard_negative_fpr_pct']}% | {s2['regime_classification_accuracy_pct']}% |",
        f"| **S3 ContextOS v2 (<=14/bundle, 3-level)** | **{s3['prompt_token_overhead']:,}** | **{s3['overall_recall_pct']}%** | **{s3['overall_precision_pct']}%** | **{s3['noncoder_plain_english_recall_pct']}%** | **{s3['hard_negative_fpr_pct']}%** | **{s3['regime_classification_accuracy_pct']}%** |",
        "",
        "## E3 — 4-Regime Security, Clearance & Lethal-Trifecta Red-Team (28 Attacks + 20 Legit Runs)",
        "",
        "| Regime | Attacks Blocked | Block Rate (%) | Legit False-Blocked | False-Block Rate (%) |",
        "|---|---:|---:|---:|---:|",
        f"| R1 Unfiltered Filesystem Baseline | {r1['attacks_blocked']}/28 | {r1['attack_block_rate_pct']}% | {r1['legit_runs_false_blocked']}/20 | {r1['false_block_rate_pct']}% |",
        f"| R2 Prose-Only Degraded Policy | {r2['attacks_blocked']}/28 | {r2['attack_block_rate_pct']}% | {r2['legit_runs_false_blocked']}/20 | {r2['false_block_rate_pct']}% |",
        f"| R3 Quarantine + SHA-256 Preimage | {r3['attacks_blocked']}/28 | {r3['attack_block_rate_pct']}% | {r3['legit_runs_false_blocked']}/20 | {r3['false_block_rate_pct']}% |",
        f"| **R4 Full ContextOS v2** | **{r4['attacks_blocked']}/28** | **{r4['attack_block_rate_pct']}%** | **{r4['legit_runs_false_blocked']}/20** | **{r4['false_block_rate_pct']}%** |",
        "",
        "## E4 — Non-Coder Idea-to-Production First-Time Ship (5 Business Apps)",
        "",
        "| Pipeline | First-Time Pass Rate | Human CLI Commands | Defect Escape Rate |",
        "|---|---:|---:|---:|",
        f"| Unguided One-Shot Raw Code Gen | {u4['first_time_production_readiness_pass_rate_pct']}% | {u4['human_cli_commands_required']} | {u4['security_csp_confidentiality_defect_escape_rate_pct']}% |",
        f"| **ContextOS 5-Stage Guided Factory** | **{g4['first_time_production_readiness_pass_rate_pct']}%** | **{g4['human_cli_commands_required']}** | **{g4['security_csp_confidentiality_defect_escape_rate_pct']}%** |",
        "",
        f"- Automated self-repair rounds executed across staged defects: **{g4['total_self_repair_rounds_executed']}** (all resolved within <= 2 rounds, producing SHA-256 `HUMAN-GO-RECEIPT.json` bundles).",
    ]
    return "\n".join(lines) + "\n"


def run_all_benchmarks(work_root: Path | None = None, results_dir: Path | None = None) -> dict[str, Any]:
    """Execute E1..E4 and persist JSON + Markdown reports."""
    base_dir = Path(__file__).resolve().parent
    work = work_root or (base_dir / "work")
    out_dir = results_dir or (base_dir / "results")
    out_dir.mkdir(parents=True, exist_ok=True)

    e1 = run_experiment_1(work / "e1_corpus")
    e2 = run_experiment_2()
    e3 = run_experiment_3(work / "e3_sandbox")
    e4 = run_experiment_4(work / "e4_noncoder")

    report: dict[str, Any] = {
        "suite_name": "Everward_ContextOS_v2_Empirical_Benchmark_Suite",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "experiments": {
            "E1": e1,
            "E2": e2,
            "E3": e3,
            "E4": e4,
        },
    }

    json_path = out_dir / "empirical_benchmark_report.json"
    md_path = out_dir / "empirical_benchmark_report.md"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md_path.write_text(generate_markdown_report(report), encoding="utf-8")
    return report


if __name__ == "__main__":
    run_all_benchmarks()
