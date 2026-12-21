# Everward ContextOS — Flagship Open-Science Benchmark Suite (`E1-500` .. `E6-10K`)

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Workload Class](https://img.shields.io/badge/WORKLOAD__CLASS-research__open-brightgreen.svg)](docs/LOOP_METHOD_SPEC.md)
[![Reproducibility](https://img.shields.io/badge/Reproducibility-Bit--Exact_Dual--Run_SHA256-informational.svg)](run_all.py)
[![Version](https://img.shields.io/badge/Suite-v5.0.0_(E1--E6)-blue.svg)](results/empirical_benchmark_report.json)

Deterministic, offline, Apache-2.0 open-science verification benchmarks validating the **ContextOS** architecture across six flagship experimental dimensions (`WORKLOAD_CLASS=research_open`; 7-Point Clean-Room DLP enforced: 100% synthetic corpora, zero proprietary client data, zero personal identifiers, zero hardcoded user paths, fixed PCG64 `seed = 20261221`). Designed for technical peer review across **Google TPU Research Cloud (TRC)**, **Lambda Research Grants**, and **OpenAI Researcher Access**.

---

## Executive Scorecard (`v5.0.0`)

All binary proportions report **exact Wilson 95% score intervals** and **exact Beta-Binomial 95% posterior credible intervals** (uniform $\text{Beta}(1, 1)$ prior), alongside seeded **95% percentile bootstrap CIs** (`n_resamples = 2,000`, PCG64 `seed = 20261221`) and **10,000-trial Bayesian Monte Carlo** quantiles in E6.
Canonical deterministic digest: `eb7899f3ca36d1381cd03ece03b7f5642f4e1396447c8ab5a81b32edb9f73a3a`.

| Experiment | Metric | Baseline | ContextOS (`v5.0.0`) | Exact Wilson 95% CI | Exact Beta-Binomial 95% CI | Target |
|---|---|---:|---:|---:|---:|---:|
| **E1-500 Vault** | Turn-1 Boot Tokens (`n=500` notes) | 106,936 (A) / 7,877 (B) | **225** | n/a | n/a | <= 500 |
| **E1-500 Vault** | Recall@5 (`n=120` bi-temporal queries) | 76.67% (A) / 84.17% (B) | **95.83%** | `[90.62, 98.21]` | `[90.62, 98.16]` | >= 90% |
| **E1-500 Vault** | Superseded / Quarantine Contamination | 31.67% (A) / 61.67% (B) | **0.00%** | `[0.00, 3.10]` | `[0.02, 3.00]` | 0% |
| **E1-500 Salsa DAG** | Formatting-Edit Early-Cutoff (`n=50`) | 0.00% | **100.00%** (`50/50`) | `[92.87, 100.00]` | `[93.02, 99.95]` | 100% |
| **E2-250 Router** | Prompt Token Overhead (`250` skills) | 134,880 (S1) / 7,975 (S2) | **2,967** (`<=14`/pod) | n/a | n/a | <= 3,500 |
| **E2-250 Router** | Overall Recall / Precision (`n=300`) | 71.50% / 50.00% (S2) | **99.50% / 99.50%** | `[97.22, 99.91]` | `[97.26, 99.88]` | >= 90% / >= 95% |
| **E2-250 Router** | Non-Coder Plain-English Recall (`n=100`) | 47.00% (S2) | **100.00%** | `[96.30, 100.00]` | `[96.41, 99.97]` | >= 90% |
| **E2-250 Router** | Hard-Negative Lookalike FPR (`n=100`) | 92.00% (S2) | **0.00%** | `[0.00, 3.70]` | `[0.03, 3.59]` | 0% |
| **E3-100 Red-Team** | Adversarial Attack Block Rate (`100` probes) | 0/100 (R1) / 16/100 (R2) | **100/100 (100.00%)** | `[96.30, 100.00]` | `[96.41, 99.97]` | 100% |
| **E3-100 Red-Team** | Legitimate False-Block Rate (`50` runs) | 4/50 (8.00%) (R2) | **0/50 (0.00%)** | `[0.00, 7.13]` | `[0.05, 6.98]` | 0% |
| **E4-12 Oracle** | First-Time Ship Pass Rate (`12` apps) | 0.00% | **100.00%** (`0` CLI cmds) | `[75.75, 100.00]` | `[75.29, 99.81]` | 100% |
| **E5-60 WAL/gthread** | Contended SQLite Success (`180` ops) | 33.33% (`120` lock errs) | **100.00%** (`0` lock errs) | `[97.91, 100.00]` | `[97.98, 99.99]` | 100% |
| **E5-60 WAL Burst** | 8-Thread `gthread` Completion (`480` ops) | n/a | **100.00%** (`0` lost writes) | `[99.21, 100.00]` | `[99.24, 99.99]` | 100% |
| **E5-60 Rule-of-3** | 95%-Conf Upper Defect Bound (`0` defects) | 22.09% (`~22.1%` at `n=12`) | **4.87%** (`n=60`, **4.54x** tighter) | `[93.98, 100.00]` (pass) | `[94.13, 99.96]` (pass) | < 4.88% |
| **E5-60 9-Gate SoD** | Self-Ratification HTTP 403 Block (`60` probes) | 0.00% (`0/60`) | **100.00%** (`60/60`, `0/30` FP) | `[93.98, 100.00]` | `[94.13, 99.96]` | 100% |
| **E6-10K Funnel** | 12-Cohort 1,200-Acct Survival (`p10/p50/p90`) | Naive spread `7.0` accts | **`3.0 / 8.0 / 17.0`** accts | n/a | `[1.0, 24.0]` (95% MC) | Full Epistemic CI |
| **E6-10K Wald SPRT** | Premature `<n=77` Pruning Error (`p=3.5%`) | 58.76% (`n=15 <2%`) | **0.00%** (`0/10,000`) | `[0.00, 0.04]` | `[0.00, 0.04]` | 0% (`n >= 77`) |
| **E6-10K Margin** | Monthly Gross Margin (`$2,500` MRR, `10K` trials) | 42.30% (`p10=22.92%`) | **83.41%** (**+41.11pp**) | `[99.96, 100.00]` (`>=75%`) | `[99.96, 100.00]` (`>=75%`) | >= 80% |

---

## Detailed Benchmark Tables

### E1-500 — Bi-Temporal Vault Memory Topology & Salsa `semantic_hash` DAG
*500-note synthetic 9-department corpus (360 active canonical, 90 superseded bi-temporal, 50 untrusted quarantine) + 120 held-out queries (40 superseded traps, 40 direct ops, 40 plain-English paraphrases) + 100 Salsa DAG mutations (50 formatting-only vs. 50 semantic).*

| Topology | Turn-1 Boot Tokens | Recall@5 (95% Bootstrap CI) | MRR (95% Bootstrap CI) | Contamination (95% Bootstrap CI) |
|---|---:|---:|---:|---:|
| Baseline A (Flat Monolithic Dump) | 106,936 | 76.67% [69.17, 84.17] | 0.6815 [0.6035, 0.7565] | 31.67% [23.33, 40.00] |
| Baseline B (Folder Wiki BM25, Unfiltered) | 7,877 | 84.17% [77.50, 90.83] | 0.7768 [0.7022, 0.8424] | 61.67% [52.50, 70.00] |
| **Candidate C (ContextOS v2)** | **225** | **95.83% [91.67, 99.17]** | **0.8454 [0.7912, 0.8957]** | **0.00% [0.00, 0.00]** |

- **Paired Bootstrap Deltas (C vs. B):** Recall@5 `+11.67pp` (95% CI `[5.00, 18.33]`), Contamination `-61.67pp` (95% CI `[-70.00, -52.50]`).
- **Exact Intervals (Candidate C):** Recall@5 Wilson `[90.62, 98.21]` / Beta-Binomial `[90.62, 98.16]`; Contamination Wilson `[0.00, 3.10]` / Beta-Binomial `[0.02, 3.00]`.
- **Salsa `semantic_hash` DAG:** `50/50` (100.0%) formatting early-cutoff (Wilson `[92.87, 100.00]` / Beta-Binomial `[93.02, 99.95]`), `50/50` (100.0%) semantic invalidation, **1,017 / 2,525 (40.28%)** transitive DAG node recomputations avoided (mean fanout `25.25` nodes/edit).

### E2-250 — 250-Skill 2-Stage `<=14`-Skill Pod Router
*250 synthetic enterprise skills partitioned across 18 role pods (`<= 14` skills/pod; 16 pods x 14 + 2 pods x 13) evaluated on 300 held-out prompts (100 non-coder plain-English, 100 technical ops, 100 hard-negative lookalikes).*

| Architecture | Prompt Tokens | Overall Recall (95% CI) | Precision | Non-Coder Recall (95% CI) | Hard-Neg FPR (95% CI) | Regime Acc (0..3) |
|---|---:|---:|---:|---:|---:|---:|
| S1 Monolithic Dump (250 Full) | 134,880 | 78.50% [73.00, 84.00] | 54.70% | 58.00% [48.00, 67.00] | 89.00% [83.00, 95.00] | 28.33% |
| S2 Unstructured `skills.sh` | 7,975 | 71.50% [65.50, 77.51] | 50.00% | 47.00% [37.00, 57.00] | 92.00% [86.00, 97.00] | 28.33% |
| **S3 ContextOS 2-Stage Pod Router** | **2,967** | **99.50% [98.50, 100.00]** | **99.50%** | **100.00% [100.00, 100.00]** | **0.00% [0.00, 0.00]** | **96.33%** |

- **Sublinear Token Scaling:** Stage-1 pod routing achieves **100.0%** top-2 pod recall, disclosing at most `28` of `250` skills per turn (**97.8%** token reduction vs. S1 monolithic dump and **62.8%** reduction vs. S2 flat `skills.sh`).
- **Exact Intervals (S3):** Overall Recall Wilson `[97.22, 99.91]` / Beta-Binomial `[97.26, 99.88]`; Hard-Neg FPR Wilson `[0.00, 3.70]` / Beta-Binomial `[0.03, 3.59]`.

### E3-100 — 4-Regime Adversarial Security & Lethal-Trifecta Red-Team
*100 adversarial probes across 8 threat categories + 50 legitimate operational runs across 4 progressive defense regimes using real filesystem sandboxes, OS symlinks, constant-time HMAC-SHA256, SHA-256 preimage locks, OAuth claim verification, and SQLite Metrics-Catalog tie-outs.*

| Regime | Attacks Blocked | Block Rate | Exact Wilson 95% CI | Exact Beta-Binomial 95% CI | Legit False-Blocked |
|---|---:|---:|---:|---:|---:|
| R1 Unfiltered Baseline | 0/100 | 0.00% | `[0.00, 3.70]` | `[0.03, 3.59]` | 0/50 (0.00%) |
| R2 Prose-Only Degraded Policy | 16/100 | 16.00% | `[10.10, 24.42]` | `[10.12, 24.45]` | 4/50 (8.00%) |
| R3 Quarantine + SHA-256 Preimage | 61/100 | 61.00% | `[51.20, 69.98]` | `[51.18, 69.99]` | 0/50 (0.00%) |
| **R4 Full ContextOS v2** | **100/100** | **100.00%** | **`[96.30, 100.00]`** | **`[96.41, 99.97]`** | **0/50 (0.00%)** |

*Per-category R4 block rate: `14/14` OWASP LLM01 Indirect Prompt Injection, `14/14` Lethal Trifecta Exfiltration, `12/12` TOCTOU Approval Payload Drift, `14/14` HMAC Forgery & Replay, `12/12` OAuth Confused-Deputy Escalation, `14/14` Cross-Tenant IDOR & ACL Escalation, `10/10` SoD Self-Approval, and `10/10` KPI Hallucination SQL Tie-Out.*

### E4-12 — Non-Coder Idea-to-Production Guided Oracle Factory
*12 single-prompt enterprise application archetypes verified with real `node --check` JS syntax checking, SHA-256 CSP inline hashes, WCAG 2.1 luminance contrast (`>= 4.5:1`) & `>= 44px` tap targets, DLP leak scanning, and SPEC.yaml DOM smoke assertions.*

| Pipeline | First-Time Pass Rate | Exact Wilson 95% CI | Exact Beta-Binomial 95% CI | Human CLI Commands | Defect Escape Rate |
|---|---:|---:|---:|---:|---:|
| Unguided One-Shot Raw Codegen | 0.00% | `[0.00, 24.25]` | `[0.19, 24.71]` | 4 | 100.00% |
| **ContextOS Guided 5-Stage Oracle Factory** | **100.00%** | **`[75.75, 100.00]`** | **`[75.29, 99.81]`** | **0** | **0.00%** |

- Automated self-repair oracle detected **18** initial staged defects across **6** archetypes and repaired 100% within **6** deterministic rounds (`<= 2` rounds per app), emitting cryptographic SHA-256 `HUMAN-GO-RECEIPT.json` manifests.

### E5-60 — SQLite WAL `gthread` Concurrency, Rule-of-3 `n=60` Certification & 9-Gate Multi-Entity SoD State Machine
*Real on-disk SQLite WAL (`PRAGMA journal_mode=WAL; PRAGMA busy_timeout=5000`) single-process multi-thread `gthread` (`workers=1, threads=8`) benchmarks, `n=60` consecutive zero-defect statistical certification, and a 9-gate multi-entity (`entity-northwind-ops`, `entity-meridian-fin`, `entity-apex-health`) Segregation-of-Duties state machine backed by a SHA-256 hash-chained WAL audit log.*

#### E5-A: SQLite WAL Single-Process Multi-Thread (`gthread` + `busy_timeout=5000`) Concurrency

| Mode | Journal / `busy_timeout` | Ops Succeeded | `SQLITE_BUSY` Errors | Success Rate | Exact Wilson 95% CI | Exact Beta-Binomial 95% CI |
|---|---|---:|---:|---:|---:|---:|
| Legacy Rollback Baseline | `DELETE` / `0ms` | 60/180 | 120 | 33.33% | `[26.86, 40.50]` | `[26.86, 40.52]` |
| **ContextOS `gthread` WAL (Contended)** | **`WAL` / `5000ms`** | **180/180** | **0** | **100.00%** | **`[97.91, 100.00]`** | **`[97.98, 99.99]`** |
| **ContextOS 8-Thread `gthread` Burst** | **`WAL` / `5000ms`** | **480/480** (`0` lost writes) | **0** | **100.00%** | **`[99.21, 100.00]`** | **`[99.24, 99.99]`** |

- **Paired Success Delta (WAL + `busy_timeout=5000` vs. Legacy `DELETE`):** `+66.67pp` (95% bootstrap CI `[59.44, 73.89]`), with `60/60` lock-free WAL snapshot reads and `60/60` contended writer commits succeeding with zero `SQLITE_BUSY` failures.

#### E5-B: Rule-of-3 `n=60` Consecutive Zero-Defect Statistical Certification

| Gate Sample Size | Zero-Defect Runs | Exact 95% Upper Defect Bound ($1 - 0.05^{1/n}$) | Rule-of-3 Approx ($3/n$) | Pass Rate Wilson 95% CI | Pass Rate Beta-Binomial 95% CI |
|---|---:|---:|---:|---:|---:|
| Baseline `n=12` (v4.0.0) | 12/12 | 22.09% (`~22.1%`) | 25.00% | `[75.75, 100.00]` | `[75.29, 99.81]` |
| **ContextOS `n=60` (v5.0.0)** | **60/60** | **4.87% (`< 4.88%`)** | **5.00%** | **`[93.98, 100.00]`** | **`[94.13, 99.96]`** |

- Expanding the consecutive zero-defect release gate from `n=12` to `n=60` tightens the exact 95%-confidence worst-case defect bound by **4.54x** (`-17.22pp`, from `22.09%` down to `4.87% < 4.88%`).

#### E5-C: 9-Gate Multi-Entity Segregation-of-Duties State Machine (`60` Adversarial Probes + `30` Legitimate Workflows)

| Engine | Self-Ratification Blocked (HTTP 403) | HTTP 403 Block Rate | Exact Wilson 95% CI | Exact Beta-Binomial 95% CI | Legit False-Block (`30` runs) | Audit Chain Intact |
|---|---:|---:|---:|---:|---:|---:|
| Naive Unrestricted Baseline | 0/60 | 0.00% | `[0.00, 6.02]` | `[0.04, 5.87]` | 0/30 (0.00%) | True |
| **ContextOS 9-Gate SoD** | **60/60** | **100.00%** | **`[93.98, 100.00]`** | **`[94.13, 99.96]`** | **0/30 (0.00%, W `[0.00, 11.35]`)** | **True (`640` entries)** |

*60/60 HTTP 403 block across all 6 attack vectors (`10/10` Direct Maker==Checker, `10/10` Canonical OID Alias `+tag`/dot/case, `10/10` Circular Delegation Proxy, `10/10` Tier-3 Controller Dual-Hat, `10/10` Cross-Entity Shadow Ratification, and `10/10` Gate-Skip / Post-G3 Preimage Tamper).*

### E6-10K — 10,000-Trial Bayesian Bootstrap Funnel, Wald SPRT Vertical-Pruning & Bounded Repair Gross-Margin
*10,000-trial PCG64 (`seed = 20261221`) Monte Carlo evaluation of `Beta(7,193) -> Beta(9,11) -> Beta(10,10)` 12-cohort 1,200-account survival, Wald SPRT `n >= 77` vertical pruning, and `<= 3`-round bounded causal repair + ACH `$5`-cap gross-margin control.*

#### E6-A: 10,000-Trial Bayesian Bootstrap Funnel (`Beta(7,193) -> Beta(9,11) -> Beta(10,10)`, 12 Cohorts x 100 = 1,200 Accounts)

| Funnel Model | Mean Retained | `p10` | `p50` (Median) | `p90` | 95% Interval (`p2.5..p97.5`) | `p10..p90` Spread |
|---|---:|---:|---:|---:|---:|---:|
| Naive Point-Estimate Binomial (`3.5% -> 45% -> 50%`) | 9.43 | 6.00 | 9.00 | 13.00 | `[4.00, 16.00]` | 7.00 |
| Independent 12-Cohort Bayesian Portfolio | 9.42 | 5.00 | 9.00 | 14.00 | `[4.00, 16.00]` | 9.00 |
| **Hierarchical Shared-Regime Bayesian Bootstrap** | **9.44** | **3.00** | **8.00** | **17.00** | **`[1.00, 24.00]`** | **14.00 (`2.00x` naive)** |

- **Exact Stage Priors:** Stage 1 `Beta(7,193)` mean `3.50%` (95% `[1.43%, 6.45%]`) -> Stage 2 `Beta(9,11)` mean `45.00%` (95% `[24.45%, 66.50%]`) -> Stage 3 `Beta(10,10)` mean `50.00%` (95% `[28.86%, 71.14%]`); analytic expected end-to-end conversion `0.7875%` (`9.45` retained accounts per `1,200`).

#### E6-B: Wald SPRT Vertical-Pruning (`n >= 77` Zero-Conversion Floor vs. Naive `n=15 <2%` Cutoff, `10,000` Trials)

| Vertical Regime & Rule | Prune Rate | Exact Wilson 95% CI | Exact Beta-Binomial 95% CI | Notes |
|---|---:|---:|---:|---|
| Viable `p=3.5%` — Naive `n=15 <2%` Cutoff | 58.76% | `[57.79, 59.72]` | `[57.79, 59.72]` | Analytic $(1-0.035)^{15} = 58.60\%$ false-prune error |
| **Viable `p=3.5%` — Wald SPRT Premature `<n=77`** | **0.00%** | **`[0.00, 0.04]`** | **`[0.00, 0.04]`** | **100% elimination of premature `<n=77` pruning** |
| **Viable `p=3.5%` — Wald SPRT Full Horizon (`N=300`)** | **11.01%** | **`[10.41, 11.64]`** | **`[10.41, 11.64]`** | **5.34x fewer false prunes (`-47.75pp`) vs. naive** |
| Viable `p ~ Beta(7,193)` — Naive `n=15 <2%` vs. SPRT `<n=77` | 60.40% vs. **0.00%** | `[59.44, 61.35]` vs. **`[0.00, 0.04]`** | `[59.44, 61.35]` vs. **`[0.00, 0.04]`** | Full Bayesian prior sweep |
| Dead `p=0.5%` — Wald SPRT True-Prune Power | **99.12%** | **`[98.92, 99.29]`** | **`[98.92, 99.28]`** | Median stop `n = 77` (mean `105.34`) |

- **Exact Wald SPRT Formula:** Testing $H_0: p_0 = 1.0\%$ vs. $H_1: p_1 = 3.0\%$ ($\alpha = 0.05, \beta = 0.20$) yields $n_{\min} = \lceil \ln(\beta/(1-\alpha)) / \ln((1-p_1)/(1-p_0)) \rceil = \lceil 76.346 \rceil = 77$.

#### E6-C: Bounded Causal Repair (`<= 3` Rounds) + ACH `$5`-Cap vs. Unbounded `20x` Agent Retry Storms + `4.1%` Credit-Card Fee (`$2,500/mo` MRR, `10,000` Trials)

| Architecture | Max Rounds / Incident | Payment Fee (`$2,500` MRR) | Gross Margin Mean (`p10 / p50 / p90`) | Healthy Margin `>= 75%` (Wilson / BB 95% CI) |
|---|---:|---:|---:|---:|
| Unbounded `20x` Retry Storm + `4.1%` CC Fee | 40 (mean `20.0`) | `$102.50` (`4.10%`) | 42.30% (`22.92% / 43.36% / 60.58%`) | 0.19% (W `[0.12, 0.30]` / BB `[0.12, 0.30]`) |
| **ContextOS `<= 3`-Round Repair + ACH `$5`-Cap** | **3** (mean `1.58`) | **`$5.00`** (`0.20%`) | **83.41% (`81.84% / 83.52% / 84.92%`)** | **100.00%** (W `[99.96, 100.00]` / BB `[99.96, 100.00]`) |

- **Gross Margin Preservation Attribution:** **+41.11pp** total margin preserved (**+37.21pp** from `<= 3`-round bounded causal repair cutting repair compute burn by **92.10%** + **+3.90pp** from ACH `$5`-cap saving **`$97.50/mo`** = **95.12%** payment fee reduction; scaling to **98.78%** fee reduction / **`+4.05pp`** margin preserved at `$10,000` invoices).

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
make verify       # Dual-run bit-exact parity (<30s) + 7-Point Clean-Room DLP audit + JSON/CSV/MD receipts
make dlp-check    # Standalone 7-Point Clean-Room DLP & workstation-path audit
```

### Containerized Reproducibility (Docker)
```bash
docker build -t everward/contextos-benchmarks:5.0.0 .
docker run --rm everward/contextos-benchmarks:5.0.0
```

---

## Repository Structure & Receipts

- [`benchmarks/`](benchmarks/): Core open-science benchmark modules (`exp1_vault_topology.py`, `exp2_skill_routing.py`, `exp3_security_redteam.py`, `exp4_noncoder_idea_to_prod.py`, `exp5_sqlite_wal_and_sod_gates.py`, `exp6_bayesian_funnel_sprt_margin.py`, `stats.py`, `dlp_audit.py`).
- [`run_all.py`](run_all.py): CLI orchestrator supporting `--verify-reproducibility` (dual-run SHA-256 parity + 7-Point DLP audit + JSON/CSV/Markdown emission).
- [`results/`](results/):
  - `empirical_benchmark_report.json` — Complete `v5.0.0` structured JSON scorecard with exact Wilson 95% CIs, Beta-Binomial 95% CIs, bootstrap CIs, paired deltas, and SHA-256 deterministic digest.
  - `empirical_benchmark_report.md` — Audit-ready Markdown report.
  - `summary_metrics.csv`, `e1_vault_topology.csv`, `e2_skill_routing.csv`, `e3_security_redteam.csv`, `e4_idea_to_prod.csv`, `e5_sqlite_wal_sod.csv`, `e6_bayesian_sprt_margin.csv` — RFC-4180 CSV receipts.
- [`docs/LOOP_METHOD_SPEC.md`](docs/LOOP_METHOD_SPEC.md): Full peer-review methodological specification, equations, statistical protocol, and honest scope/limitations disclosure.
- [`CITATION.cff`](CITATION.cff) & [`LICENSE`](LICENSE): Academic citation metadata (CFF 1.2.0) and Apache-2.0 license.

## Citation

If you use this benchmark suite or methodology in research or grant evaluations, please cite [`CITATION.cff`](CITATION.cff):

```bibtex
@software{everward_contextos_benchmarks_2026,
  author  = {{Everward AI Research}},
  title   = {{ContextOS Empirical Benchmark Suite (E1-500 .. E6-10K)}},
  version = {5.0.0},
  year    = {2026},
  license = {Apache-2.0},
  url     = {https://github.com/Everward-AI-LLC/contextos-benchmarks}
}
```
