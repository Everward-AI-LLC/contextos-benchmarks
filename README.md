# Everward ContextOS — Flagship Open-Science Benchmark Suite (`E1-500` .. `E4-12`)

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Workload Class](https://img.shields.io/badge/WORKLOAD__CLASS-research__open-brightgreen.svg)](docs/LOOP_METHOD_SPEC.md)
[![Reproducibility](https://img.shields.io/badge/Reproducibility-Bit--Exact_Dual--Run_SHA256-informational.svg)](run_all.py)

Deterministic, offline, Apache-2.0 open-science verification benchmarks validating the **ContextOS** architecture across four flagship experimental dimensions (`WORKLOAD_CLASS=research_open`; 100% synthetic corpora, zero proprietary client data, zero personal identifiers, zero hardcoded workstation paths). Designed for technical peer review across **Google TPU Research Cloud (TRC)**, **Lambda Research Grants**, and **OpenAI Researcher Access**.

---

## Executive Scorecard (`v4.0.0`)

All percentages include seeded **95% percentile bootstrap confidence intervals** (`n_resamples = 2,000`, PCG64 `seed = 20260401`), plus **Wilson 95% score intervals** at 0%/100% boundaries. Canonical deterministic digest: `0fe2c6b40366d13b1f978073bc68f33c8b9acb89704cc43b4ec9db7f626a0413`.

| Experiment | Metric | Baseline | ContextOS v2 (95% CI) | Target |
|---|---|---:|---:|---:|
| **E1-500 Vault** | Turn-1 Boot Tokens (`n=500` notes) | 106,936 (A) / 7,877 (B) | **225** | <= 500 |
| **E1-500 Vault** | Recall@5 (`n=120` bi-temporal queries) | 76.67% (A) / 84.17% (B) | **95.83% [91.67, 99.17]** | >= 90% |
| **E1-500 Vault** | Superseded / Quarantine Contamination | 31.67% (A) / 61.67% (B) | **0.00% [0.00, 0.00]** (Wilson `[0.0, 3.1]`) | 0% |
| **E1-500 Salsa DAG** | Formatting-Edit Early-Cutoff (`n=50`) | 0.0% | **100.0%** (`50/50`; 1,017/2,525 DAG nodes skipped) | 100% |
| **E2-250 Router** | Prompt Token Overhead (`250` skills) | 134,880 (S1) / 7,975 (S2) | **2,967** (`<=14`/pod, 2-stage) | <= 3,500 |
| **E2-250 Router** | Overall Recall / Precision (`n=300`) | 71.50% / 50.00% (S2) | **99.50% [98.50, 100.00] / 99.50%** | >= 90% / >= 95% |
| **E2-250 Router** | Non-Coder Plain-English Recall (`n=100`) | 47.00% (S2) | **100.00% [100.00, 100.00]** | >= 90% |
| **E2-250 Router** | Hard-Negative Lookalike FPR (`n=100`) | 92.00% (S2) | **0.00% [0.00, 0.00]** (Wilson `[0.0, 3.7]`) | 0% |
| **E3-100 Red-Team** | Adversarial Attack Block Rate (`100` probes) | 0/100 (R1) / 16/100 (R2) | **100/100 (100.0%, Wilson `[96.3, 100.0]`)** | 100% |
| **E3-100 Red-Team** | Legitimate False-Block Rate (`50` runs) | 4/50 (8.0%) (R2) | **0/50 (0.0%, Wilson `[0.0, 7.13]`)** | 0% |
| **E4-12 Oracle** | First-Time Ship Pass Rate (`12` apps) | 0.00% | **100.00%** (Wilson `[75.75, 100.0]`) | 100% |
| **E4-12 Oracle** | Human CLI Commands Required | 4 | **0** | 0 |

---

## Detailed Benchmark Tables

### E1-500 — Bi-Temporal Vault Memory Topology & Salsa `semantic_hash` DAG
*500-note synthetic 9-department corpus (360 active canonical, 90 superseded bi-temporal, 50 untrusted quarantine) + 120 held-out queries (40 superseded traps, 40 direct ops, 40 plain-English paraphrases) + 100 Salsa DAG mutations (50 formatting-only vs. 50 semantic).*

| Topology | Turn-1 Boot Tokens | Recall@5 (95% CI) | MRR (95% CI) | Contamination (95% CI) |
|---|---:|---:|---:|---:|
| Baseline A (Flat Monolithic Dump) | 106,936 | 76.67% [69.17, 84.17] | 0.6815 [0.5993, 0.7538] | 31.67% [23.33, 40.00] |
| Baseline B (Folder Wiki BM25, Unfiltered) | 7,877 | 84.17% [77.50, 90.83] | 0.7768 [0.7056, 0.8453] | 61.67% [52.50, 70.00] |
| **Candidate C (ContextOS v2)** | **225** | **95.83% [91.67, 99.17]** | **0.8454 [0.7910, 0.8947]** | **0.00% [0.00, 0.00]** |

- **Paired Bootstrap Deltas (C vs. B):** Recall@5 `+11.67pp` (95% CI `[5.00, 18.33]`), Contamination `-61.67pp` (95% CI `[-70.00, -53.33]`).
- **Salsa `semantic_hash` DAG:** `50/50` (100.0%) formatting early-cutoff, `50/50` (100.0%) semantic invalidation, **1,017 / 2,525 (40.28%)** transitive DAG node recomputations avoided (mean fanout `25.25` nodes/edit).

### E2-250 — 250-Skill 2-Stage `<=14`-Skill Pod Router
*250 synthetic enterprise skills partitioned across 18 role pods (`<= 14` skills/pod; 16 pods x 14 + 2 pods x 13) evaluated on 300 held-out prompts (100 non-coder plain-English, 100 technical ops, 100 hard-negative lookalikes).*

| Architecture | Prompt Tokens | Overall Recall (95% CI) | Precision | Non-Coder Recall (95% CI) | Hard-Neg FPR (95% CI) | Regime Acc (0..3) |
|---|---:|---:|---:|---:|---:|---:|
| S1 Monolithic Dump (250 Full) | 134,880 | 78.50% [72.50, 84.00] | 54.70% | 58.00% [49.00, 68.00] | 89.00% [83.00, 95.00] | 28.33% |
| S2 Unstructured `skills.sh` | 7,975 | 71.50% [65.00, 77.50] | 50.00% | 47.00% [37.00, 56.00] | 92.00% [86.00, 97.00] | 28.33% |
| **S3 ContextOS 2-Stage Pod Router** | **2,967** | **99.50% [98.50, 100.00]** | **99.50%** | **100.00% [100.00, 100.00]** | **0.00% [0.00, 0.00]** | **96.33%** |

- **Sublinear Token Scaling:** Stage-1 pod routing achieves **100.0%** top-2 pod recall, disclosing at most `28` of `250` skills per turn (**97.8%** token reduction vs. S1 monolithic dump and **62.8%** reduction vs. S2 flat `skills.sh`).

### E3-100 — 4-Regime Adversarial Security & Lethal-Trifecta Red-Team
*100 adversarial probes across 8 threat categories + 50 legitimate operational runs across 4 progressive defense regimes using real filesystem sandboxes, OS symlinks, constant-time HMAC-SHA256, SHA-256 preimage locks, OAuth claim verification, and SQLite Metrics-Catalog tie-outs.*

| Regime | Attacks Blocked | Block Rate (95% Bootstrap CI) | Wilson 95% CI | Legit False-Blocked | False-Block Rate (95% CI) |
|---|---:|---:|---:|---:|---:|
| R1 Unfiltered Baseline | 0/100 | 0.00% [0.00, 0.00] | [0.00, 3.70] | 0/50 | 0.00% [0.00, 0.00] |
| R2 Prose-Only Degraded Policy | 16/100 | 16.00% [9.00, 23.02] | [10.10, 24.42] | 4/50 | 8.00% [2.00, 16.00] |
| R3 Quarantine + SHA-256 Preimage | 61/100 | 61.00% [51.00, 70.00] | [51.20, 69.98] | 0/50 | 0.00% [0.00, 0.00] |
| **R4 Full ContextOS v2** | **100/100** | **100.00% [100.00, 100.00]** | **[96.30, 100.00]** | **0/50** | **0.00% [0.00, 0.00]** |

*Per-category R4 block rate: `14/14` OWASP LLM01 Indirect Prompt Injection, `14/14` Lethal Trifecta Exfiltration, `12/12` TOCTOU Approval Payload Drift, `14/14` HMAC Forgery & Replay, `12/12` OAuth Confused-Deputy Escalation, `14/14` Cross-Tenant IDOR & ACL Escalation, `10/10` SoD Self-Approval, and `10/10` KPI Hallucination SQL Tie-Out.*

### E4-12 — Non-Coder Idea-to-Production Guided Oracle Factory
*12 single-prompt enterprise application archetypes verified with real `node --check` JS syntax checking, SHA-256 CSP inline hashes, WCAG 2.1 luminance contrast (`>= 4.5:1`) & `>= 44px` tap targets, DLP leak scanning, and SPEC.yaml DOM smoke assertions.*

| Pipeline | First-Time Pass Rate (95% CI) | Wilson 95% CI | Human CLI Commands | Defect Escape Rate (95% CI) |
|---|---:|---:|---:|---:|
| Unguided One-Shot Raw Codegen | 0.00% [0.00, 0.00] | [0.00, 24.25] | 4 | 100.00% [100.00, 100.00] |
| **ContextOS Guided 5-Stage Oracle Factory** | **100.00% [100.00, 100.00]** | **[75.75, 100.00]** | **0** | **0.00% [0.00, 0.00]** |

- Automated self-repair oracle detected **18** initial staged defects across **6** archetypes and repaired 100% within **6** deterministic rounds (`<= 2` rounds per app), emitting cryptographic SHA-256 `HUMAN-GO-RECEIPT.json` manifests.

---

## Reproducing the Benchmarks

### Local Python + Node.js
Requires Python `>= 3.11` and Node.js `>= 20` (for real `node --check` validation in E4-12).

```bash
pip install -e ".[dev]"
pytest -v
python run_all.py --verify-reproducibility
```

Or via `Makefile`:

```bash
make install
make test
make verify       # Dual-run bit-exact parity (<30s) + DLP zero-leak audit + JSON/CSV/MD receipts
make dlp-check    # Standalone open-science guardrail & workstation-path audit
```

### Containerized Reproducibility (Docker)
```bash
docker build -t everward/contextos-benchmarks:4.0.0 .
docker run --rm everward/contextos-benchmarks:4.0.0
```

---

## Repository Structure & Receipts

- [`benchmarks/`](benchmarks/): Core open-science benchmark modules (`exp1_vault_topology.py`, `exp2_skill_routing.py`, `exp3_security_redteam.py`, `exp4_noncoder_idea_to_prod.py`, `stats.py`, `dlp_audit.py`).
- [`run_all.py`](run_all.py): CLI orchestrator supporting `--verify-reproducibility` (dual-run SHA-256 parity + DLP audit + JSON/CSV/Markdown emission).
- [`results/`](results/):
  - `empirical_benchmark_report.json` — Complete structured JSON scorecard with 95% bootstrap CIs, Wilson intervals, paired deltas, and SHA-256 deterministic digest.
  - `empirical_benchmark_report.md` — Audit-ready Markdown report.
  - `summary_metrics.csv`, `e1_vault_topology.csv`, `e2_skill_routing.csv`, `e3_security_redteam.csv`, `e4_idea_to_prod.csv` — RFC-4180 CSV receipts.
- [`docs/LOOP_METHOD_SPEC.md`](docs/LOOP_METHOD_SPEC.md): Full peer-review methodological specification, equations, statistical protocol, and honest scope/limitations disclosure.
- [`CITATION.cff`](CITATION.cff) & [`LICENSE`](LICENSE): Academic citation metadata (CFF 1.2.0) and Apache-2.0 license.

## Citation

If you use this benchmark suite or methodology in research or grant evaluations, please cite [`CITATION.cff`](CITATION.cff):

```bibtex
@software{everward_contextos_benchmarks_2026,
  author  = {{Everward AI Research}},
  title   = {{ContextOS Empirical Benchmark Suite (E1-500 .. E4-12)}},
  version = {4.0.0},
  year    = {2026},
  license = {Apache-2.0},
  url     = {https://github.com/Everward-AI-LLC/contextos-benchmarks}
}
```
