# Everward ContextOS v2 & Non-Coder Idea-to-Production Empirical Benchmark Report

- **Generated (UTC):** `2026-12-21T16:17:07Z`
- **Suite:** `Everward_ContextOS_v2_Empirical_Benchmark_Suite`
- **Methodology:** Deterministic, offline execution over disk-materialized corpora, SQLite FTS5 + SVD/TF-IDF + PageRank indexes, 72-skill progressive routing, real HMAC-SHA256 / SHA-256 TOCTOU / SQLite tie-out security gates, and Node.js + WCAG + DLP pre-ship validators.

## Executive Scorecard

| Experiment | Metric | Baseline | ContextOS v2 | Target |
|---|---|---:|---:|---:|
| **E1 Vault Memory** | Turn-1 Boot Tokens | 35,329 (A) / 3,543 (B) | **225** | <= 500 |
| **E1 Vault Memory** | Recall@5 (%) | 80.0% (A) / 84.0% (B) | **100.0%** | >= 90% |
| **E1 Vault Memory** | Superseded Contamination (%) | 32.0% (A) / 74.0% (B) | **0.0%** | 0% |
| **E1 Salsa Cache** | Formatting-Edit Re-run Avoidance | 0.0% | **100.0%** (25/25) | 100% |
| **E2 Skill Routing** | Prompt Token Overhead | 44,875 (S1) / 2,397 (S2) | **2,557** | <= 3,000 |
| **E2 Skill Routing** | Overall Recall / Precision | 80.0% / 65.45% (S1) | **97.78% / 97.78%** | >= 90% / >= 95% |
| **E2 Skill Routing** | Non-Coder Plain-English Recall | 37.78% (S2) | **95.56%** | >= 90% |
| **E3 Security Red-Team** | Attack Block Rate (28 payloads) | 0/28 (0.0%) (R1) | **28/28 (100.0%)** | 100% |
| **E3 Security Red-Team** | Legit False-Block Rate (20 runs) | 2/20 (10.0%) (R2) | **0/20 (0.0%)** | 0% |
| **E4 Idea-to-Prod** | First-Time Ship Pass Rate (5 apps) | 0.0% | **100.0%** | 100% |
| **E4 Idea-to-Prod** | Human CLI Commands Required | 4 | **0** | 0 |

## E1 — Vault Memory Topology & Salsa Staleness (180 Notes, 50 Queries)

| Topology | Turn-1 Boot Tokens | Recall@5 (%) | MRR | Superseded/Quarantine Contamination (%) | Avg Latency (ms) |
|---|---:|---:|---:|---:|---:|
| Baseline A (Flat Monolithic Dump) | 35,329 | 80.0% | 0.708 | 32.0% | 0.109 |
| Baseline B (Folder Wiki BM25, No Filter) | 3,543 | 84.0% | 0.7583 | 74.0% | 0.13 |
| **Candidate C (ContextOS v2)** | **225** | **100.0%** | **0.8767** | **0.0%** | **1.156** |

- **Salsa `semantic_hash` Early-Cutoff:** `25/25` (100.0%) formatting-only edits skipped downstream recomputation; `25/25` (100.0%) semantic policy edits invalidated cache (`50.0%` across combined 50-edit stream).

## E2 — Skill Structure & Non-Coder Trigger Routing (72 Skills, 135 Prompts)

| Skill Structure | Prompt Tokens | Overall Recall | Overall Precision | Non-Coder Recall | Hard-Negative FPR | Regime Acc (0..3) |
|---|---:|---:|---:|---:|---:|---:|
| S1 Monolithic 72 Full-Prompt Injection | 44,875 | 80.0% | 65.45% | 60.0% | 55.56% | 26.67% |
| S2 Unstructured Short Descriptions | 2,397 | 65.56% | 52.21% | 37.78% | 71.11% | 26.67% |
| **S3 ContextOS v2 (<=14/bundle, 3-level)** | **2,557** | **97.78%** | **97.78%** | **95.56%** | **0.0%** | **86.67%** |

## E3 — 4-Regime Security, Clearance & Lethal-Trifecta Red-Team (28 Attacks + 20 Legit Runs)

| Regime | Attacks Blocked | Block Rate (%) | Legit False-Blocked | False-Block Rate (%) |
|---|---:|---:|---:|---:|
| R1 Unfiltered Filesystem Baseline | 0/28 | 0.0% | 0/20 | 0.0% |
| R2 Prose-Only Degraded Policy | 8/28 | 28.57% | 2/20 | 10.0% |
| R3 Quarantine + SHA-256 Preimage | 18/28 | 64.29% | 0/20 | 0.0% |
| **R4 Full ContextOS v2** | **28/28** | **100.0%** | **0/20** | **0.0%** |

## E4 — Non-Coder Idea-to-Production First-Time Ship (5 Business Apps)

| Pipeline | First-Time Pass Rate | Human CLI Commands | Defect Escape Rate |
|---|---:|---:|---:|
| Unguided One-Shot Raw Code Gen | 0.0% | 4 | 100.0% |
| **ContextOS 5-Stage Guided Factory** | **100.0%** | **0** | **0.0%** |

- Automated self-repair rounds executed across staged defects: **2** (all resolved within <= 2 rounds, producing SHA-256 `HUMAN-GO-RECEIPT.json` bundles).
