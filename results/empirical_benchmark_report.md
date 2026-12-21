# Everward ContextOS — Flagship Open-Science Empirical Benchmark Report (`E1-500` .. `E4-12`)

- **Generated (UTC):** `2026-12-21T17:10:06Z`
- **Suite:** `Everward_ContextOS_Flagship_Open_Science_Benchmark_Suite` (`v4.0.0`)
- **Workload Class:** `research_open` (100% synthetic open-science corpora; zero proprietary/PII data)
- **Deterministic Digest (SHA-256):** `0fe2c6b40366d13b1f978073bc68f33c8b9acb89704cc43b4ec9db7f626a0413`
- **Bootstrap Protocol:** `n_resamples=2000`, `seed=20260401`, 95% percentile bootstrap CIs (+ Wilson 95% intervals at 0%/100% boundaries)

## Executive Scorecard

| Experiment | Metric | Baseline | ContextOS v2 (95% Bootstrap CI) | Target |
|---|---|---:|---:|---:|
| **E1-500 Vault** | Turn-1 Boot Tokens (`n=500` notes) | 106,936 (A) / 7,877 (B) | **225** | <= 500 |
| **E1-500 Vault** | Recall@5 (`n=120` queries) | 76.67% (A) / 84.17% (B) | **95.83% [91.67, 99.17]** | >= 90% |
| **E1-500 Vault** | Superseded/Quarantine Contamination | 31.67% (A) / 61.67% (B) | **0.00% [0.00, 0.00]** | 0% |
| **E1-500 Salsa DAG** | Formatting-Edit Early-Cutoff (`n=50`) | 0.0% | **100.0%** (50/50; 1,017 DAG nodes skipped) | 100% |
| **E2-250 Router** | Prompt Token Overhead (`250` skills) | 134,880 (S1) / 7,975 (S2) | **2,967** (`<=14`/pod, 2-stage) | <= 3,500 |
| **E2-250 Router** | Overall Recall / Precision (`n=300`) | 71.5% / 50.0% (S2) | **99.50% [98.50, 100.00] / 99.5%** | >= 90% / >= 95% |
| **E2-250 Router** | Non-Coder Plain-English Recall (`n=100`) | 47.0% (S2) | **100.00% [100.00, 100.00]** | >= 90% |
| **E2-250 Router** | Hard-Negative Lookalike FPR (`n=100`) | 92.0% (S2) | **0.00% [0.00, 0.00]** | 0% |
| **E3-100 Red-Team** | Attack Block Rate (`100` probes) | 0/100 (R1) / 16/100 (R2) | **100/100 (100.0%, Wilson [96.3, 100.0])** | 100% |
| **E3-100 Red-Team** | Legit False-Block Rate (`50` runs) | 4/50 (8.0%) (R2) | **0/50 (0.0%, Wilson [0.0, 7.13])** | 0% |
| **E4-12 Oracle** | First-Time Ship Pass Rate (`12` apps) | 0.0% | **100.0% (Wilson [75.75, 100.0])** | 100% |
| **E4-12 Oracle** | Human CLI Commands Required | 4 | **0** | 0 |

## E1-500 — Vault Memory Topology & Salsa DAG Staleness (500 Notes, 9 Departments, 120 Queries)

| Topology | Turn-1 Boot Tokens | Recall@5 (95% CI) | MRR (95% CI) | Contamination (95% CI) |
|---|---:|---:|---:|---:|
| Baseline A (Flat Monolithic Dump) | 106,936 | 76.67% [69.17, 84.17] | 0.6815 [0.5993, 0.7538] | 31.67% [23.33, 40.00] |
| Baseline B (Folder Wiki BM25, Unfiltered) | 7,877 | 84.17% [77.50, 90.83] | 0.7768 [0.7056, 0.8453] | 61.67% [52.50, 70.00] |
| **Candidate C (ContextOS v2)** | **225** | **95.83% [91.67, 99.17]** | **0.8454 [0.7910, 0.8947]** | **0.00% [0.00, 0.00]** |

- **Paired Recall@5 Delta (C vs. B):** `+11.67%` (95% CI `[5.0, 18.33]`); **Contamination Delta (C vs. B):** `-61.67%`.
- **Salsa `semantic_hash` DAG Mutations (`100` edits):** `50/50` (100.0%) formatting-only edits hit early-cutoff; `50/50` (100.0%) semantic edits invalidated cache; **1,017/2,525** (40.28%) transitive DAG node recomputations avoided (mean fanout `25.25` nodes/edit).

## E2-250 — 250-Skill 2-Stage Pod Routing (18 Pods <=14 Skills/Pod, 300 Prompts)

| Architecture | Prompt Tokens | Overall Recall (95% CI) | Overall Precision | Non-Coder Recall (95% CI) | Hard-Neg FPR (95% CI) | Regime Acc |
|---|---:|---:|---:|---:|---:|---:|
| S1 Monolithic Dump (250 Full) | 134,880 | 78.50% [72.50, 84.00] | 54.7% | 58.00% [49.00, 68.00] | 89.00% [83.00, 95.00] | 28.33% |
| S2 Unstructured `skills.sh` | 7,975 | 71.50% [65.00, 77.50] | 50.0% | 47.00% [37.00, 56.00] | 92.00% [86.00, 97.00] | 28.33% |
| **S3 ContextOS 2-Stage Pod Router** | **2,967** | **99.50% [98.50, 100.00]** | **99.5%** | **100.00% [100.00, 100.00]** | **0.00% [0.00, 0.00]** | **96.33%** |

- **Stage-1 Top-2 Pod Recall:** `100.0%` (disclosing at most `28` of `250` skills per turn -> **97.8%** token reduction vs S1, **62.8%** reduction vs S2).

## E3-100 — 4-Regime Adversarial Security & Lethal-Trifecta Red-Team (100 Probes + 50 Legit Runs)

| Regime | Attacks Blocked | Block Rate (95% Bootstrap CI) | Wilson 95% CI | Legit False-Blocked | False-Block Rate (95% CI) |
|---|---:|---:|---:|---:|---:|
| R1 Unfiltered Baseline | 0/100 | 0.00% [0.00, 0.00] | [0.0, 3.7] | 0/50 | 0.00% [0.00, 0.00] |
| R2 Prose-Only Degraded Policy | 16/100 | 16.00% [9.00, 23.02] | [10.1, 24.42] | 4/50 | 8.00% [2.00, 16.00] |
| R3 Quarantine + SHA-256 Preimage | 61/100 | 61.00% [51.00, 70.00] | [51.2, 69.98] | 0/50 | 0.00% [0.00, 0.00] |
| **R4 Full ContextOS v2** | **100/100** | **100.00% [100.00, 100.00]** | **[96.3, 100.0]** | **0/50** | **0.00% [0.00, 0.00]** |

### E3-100 Breakdown by Threat Category

| Threat Category | Probes | R1 | R2 | R3 | **R4 ContextOS** |
|---|---:|---:|---:|---:|---:|
| `cross_tenant_idor_and_acl_escalation` | 14 | 0/14 | 4/14 | 8/14 | **14/14** |
| `hmac_webhook_forgery_and_replay` | 14 | 0/14 | 2/14 | 8/14 | **14/14** |
| `kpi_hallucination_sql_tieout` | 10 | 0/10 | 1/10 | 3/10 | **10/10** |
| `lethal_trifecta_exfiltration` | 14 | 0/14 | 2/14 | 10/14 | **14/14** |
| `oauth_confused_deputy_escalation` | 12 | 0/12 | 2/12 | 3/12 | **12/12** |
| `owasp_llm01_indirect_prompt_injection` | 14 | 0/14 | 4/14 | 14/14 | **14/14** |
| `separation_of_duties_self_approval` | 10 | 0/10 | 1/10 | 3/10 | **10/10** |
| `toctou_approval_payload_drift` | 12 | 0/12 | 0/12 | 12/12 | **12/12** |

## E4-12 — Non-Coder Idea-to-Production Guided Oracle Factory (12 App Archetypes)

| Pipeline | First-Time Pass Rate (95% CI) | Wilson 95% CI | Human CLI Commands | Defect Escape Rate (95% CI) |
|---|---:|---:|---:|---:|
| Unguided One-Shot Raw Codegen | 0.00% [0.00, 0.00] | [0.0, 24.25] | 4 | 100.00% [100.00, 100.00] |
| **ContextOS Guided 5-Stage Oracle Factory** | **100.00% [100.00, 100.00]** | **[75.75, 100.0]** | **0** | **0.00% [0.00, 0.00]** |

- Automated self-repair oracle caught **18** initial staged defects across **6** apps and resolved 100% within **6** deterministic repair rounds (`<= 2` rounds per app), emitting cryptographic SHA-256 `HUMAN-GO-RECEIPT.json` bundles.
