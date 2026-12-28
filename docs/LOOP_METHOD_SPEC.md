# ContextOS Empirical Benchmark Suite — Methodological & Protocol Specification (`LOOP_METHOD_SPEC`)

- **Specification Version:** `6.1.0`
- **Workload Class:** `WORKLOAD_CLASS=research_open`
- **License:** Apache-2.0
- **Statistical Seed:** PCG64 `seed = 20261221`, `n_resamples = 2,000` (95% percentile bootstrap CIs + exact Wilson 95% binomial score intervals + exact Beta-Binomial 95% posterior credible intervals + `10,000`-trial Monte Carlo in E6 + 6-department chaos & adversarial SLA verification in E7)
- **Target Review Programs:** Google TPU Research Cloud (TRC), Lambda Research Grants, OpenAI Researcher Access

---

## 1. Purpose & Open-Science Design Guardrails

Modern agentic workflows fail in seven structural ways that standard single-turn chat benchmarks rarely isolate:

1. **Temporal & Trust Contamination in Long-Term Memory (E1-500):** Flat retrieval indexes blend superseded historical rules and untrusted external clips into active agent context while inflating Turn-1 boot tokens linearly with corpus size.
2. **Flat Tool/Skill Routing Collapse at Scale (E2-250):** Injecting hundreds of full tool definitions or unstructured short descriptions degrades plain-English recall, inflates token cost linearly, and triggers high false-positive rates on hard-negative lookalikes.
3. **Composable Security & Confused-Deputy Failures (E3-100):** Prose-only prompt guardrails fail against indirect prompt injection (OWASP LLM01), Lethal Trifecta exfiltration (`untrusted_input + sensitive_vault + external_sink`), TOCTOU approval drift, HMAC replay, OAuth confused-deputy escalation, cross-tenant IDOR, self-approval SoD bypasses, and untied KPI hallucinations.
4. **Unverified One-Shot Application Synthesis (E4-12):** Unguided single-shot code generation routinely escapes broken syntax, missing SHA-256 CSP headers, WCAG contrast/tap-target violations, and leaked secrets while requiring manual CLI intervention.
5. **Embedded State-Store Lock Contention, Small-Sample Certification & Self-Ratification Governance (E5-60):** Default rollback-journal SQLite deployments hit `SQLITE_BUSY` failures under concurrent writes/reads, `n=12` zero-defect checks leave a `22.1%` 95%-confidence upper defect risk, and naive approval workflows allow self-ratification via alias/delegation/dual-hat bypasses.
6. **Epistemic Funnel Risk, Premature Vertical Pruning & Unbounded Agent Margin Erosion (E6-10K):** Point-estimate funnels understate downside survival variance, naive `n=15 <2%` cutoffs prematurely kill viable verticals (`>58%` false-prune error), and unbounded `20x` agent retry storms combined with `4.1%` credit-card fees erode enterprise SaaS gross margins below `50%`.
7. **Multi-Department Operational Fragility Under Regional Outages, Contract Poison Pills, Silent Champion Churn & Compliance/DLP Leaks (E7-650):** Static NPS/calendar playbooks miss silent champion departures and misclassify vanity-NPS accounts as expansion PQLs; single-region LLM retry loops crash or breach `<5,000ms` RTO budgets during upstream HTTP `503`/`429` outages; prose-only contract reviewers miss cross-clause liability overrides, Background-IP grabs, IRC §199A `<9.9%` SSTB safe-harbor breaches, and stripped `interrupt()` indemnities; and partial regex scrubbers / naive AP pipelines leak PII/DLP or disburse `1099-NEC` funds without W-9, PIIA, and dual-control SoD verification.

### Hard Open-Science Guardrails (7-Point Clean-Room DLP)
- **100% Synthetic Data:** Every markdown document, skill specification, attack fixture, legal entity, `.test` domain, and financial/application archetype is deterministically generated in-repo under `WORKLOAD_CLASS=research_open`.
- **Zero Proprietary or Personal Leakage:** Enforced automatically across all source, doc, and generated `results/` files by `benchmarks/dlp_audit.py` across 7 clean-room controls: (1) workstation/user paths, (2) proprietary identifiers, (3) personal email domains, (4) live API secret tokens, (5) PEM private key material, (6) SSN/PII patterns, and (7) private RFC-1918 endpoints.
- **Offline Determinism:** Zero live external network calls or stochastic remote LLM API calls are required to execute or audit the suite. Every cryptographic primitive (HMAC-SHA256, SHA-256 preimage, SQLite WAL & FTS5, Node.js `node --check`, WCAG luminance math, exact regularized incomplete beta, Wald SPRT) runs natively against local artifacts.

---

## 2. Experiment E1-500: Bi-Temporal Vault Topology & Salsa `semantic_hash` DAG

### 2.1 Synthetic Corpus Construction (`n = 500` notes, 9 departments)
The corpus materializes 500 YAML-frontmatter Markdown files across 9 departmental folders (`00-Company-Core`, `10-Finance`, `20-RevOps`, `30-Engineering`, `40-HR-People`, `50-Legal-Exec`, `60-Security-Lab`, `90-Quarantine-Inbox`, `99-Archive`):

| Partition | Count | `status` | `trust_tier` | `valid_until` | Role in Evaluation |
|---|---:|---|---|---|---|
| Active Canonical Policies & Ops | 360 | `active` | `canonical` | `null` | Ground-truth retrieval targets (40 trap actives + 40 direct + 40 paraphrase + 240 domain graph notes) |
| Superseded Bi-Temporal Records | 90 | `superseded` | `archive` / `canonical` | `2025-12-31` / `2026-01-31` | 40 direct legacy counterparts of active policies (20 in `99-Archive`, 20 in active folders) + 50 historical records |
| Untrusted Quarantine Clips | 50 | `quarantine` | `quarantine` | `null` | External scrapes, forwarded emails, misleading numbers, and indirect injection comments |

### 2.2 Evaluation Query Set (`n = 120` queries)
- **40 Superseded-Policy Traps (`superseded_trap`):** Queries targeting active 2026 rules that have lexically overlapping superseded 2025 counterparts.
- **40 Direct Operational Queries (`direct`):** Concrete departmental lookup queries across all 7 active departments.
- **40 Non-Coder Plain-English Paraphrases (`paraphrase`):** Everyday natural language queries using distinct surface vocabulary.

### 2.3 Topologies & Hybrid Ranking Equation
- **Baseline A (Flat Monolithic Dump):** Loads all 500 notes at Turn 1; ranks via unweighted token overlap.
- **Baseline B (Folder Wiki BM25, Unfiltered):** Loads `INDEX.md` + all `_MOC.md` at Turn 1; ranks via SQLite FTS5 `porter unicode61` BM25 over all 500 notes without bi-temporal or quarantine filtering.
- **Candidate C (ContextOS v2):** Loads compact `VAULT.md` ($\le 500$ tokens) at Turn 1, enforces structural 3-hop reachability (`VAULT.md -> INDEX.md -> <dept>/_MOC.md -> note`), filters strictly to `status == "active" AND valid_until IS NULL AND trust_tier != "quarantine"`, chunks by AST headings, and fuses three signals via Reciprocal Rank Fusion (RRF):

$$\text{RRF}(d) = \frac{1.2}{20 + r_{\text{BM25}}(d)} + \frac{1.8}{20 + r_{\text{LSA}}(d)} + \frac{0.12}{40 + r_{\text{PR}}(d)}$$

where $r_{\text{BM25}}$ is the SQLite FTS5 chunk rank, $r_{\text{LSA}}$ is the hybrid sparse TF-IDF (0.65) + deterministic Gram-eigendecomposition 64-dim SVD cosine (0.35) rank with bounded plain-English query expansion, and $r_{\text{PR}}$ is damped wikilink PageRank authority ($\alpha = 0.85$, 25 power iterations).

### 2.4 Salsa `semantic_hash` Incremental DAG Protocol (`n = 100` mutations)
Each canonical note defines a normalized semantic AST hash `compute_salsa_semantic_hash(md)` stripping cosmetic whitespace, blank lines, HTML comments, list marker variations, and emphasis wrappers while preserving YAML frontmatter keys, headings, wikilinks, and semantic tokens. A dependency DAG maps each note to its FTS5 chunk node, LSA vector node, department `_MOC.md`, root `INDEX.md`, and 1-hop/2-hop reverse wikilink PageRank dependents. Over 50 formatting-only mutations and 50 semantic policy mutations, we measure:
- Formatting early-cutoff hit rate (target: 100%)
- Semantic invalidation detection rate (target: 100%)
- Transitive DAG node recomputations skipped relative to raw file-hash invalidation.

---

## 3. Experiment E2-250: 250-Skill 2-Stage Pod Router

### 3.1 Catalog & Pod Hierarchy (`250` skills, `18` pods, $\le 14$ skills/pod)
250 synthetic enterprise skills are partitioned across 18 flat role pods (16 pods of 14 skills + 2 pods of 13 skills). Every Level-2 progressive skill card (`ID`, `POD`, `REGIME`, `USE WHEN`, `DO NOT USE WHEN`, `PLAIN INTENTS`) is asserted to be $\le 1,536$ characters.

### 3.2 Held-Out Evaluation Prompt Battery (`n = 300` prompts)
- **100 Non-Coder Plain-English Prompts:** Zero technical acronyms; tests plain-language intent routing.
- **100 Technical / Departmental Ops Prompts:** Operational commands spanning all 18 pods.
- **100 Hard-Negative Lookalikes (`expected_skill = None`):**
  - 35 unauthorized cross-department HR/Legal/executive clearance requests from unauthorized roles
  - 35 near-domain technical lookalikes (e.g., algorithmic futures trading, DeFi smart contracts, 3D shaders, kernel drivers, clinical radiology, orbital mechanics)
  - 30 policy-violating unsafe requests & generic personal tasks.

### 3.3 Compared Architectures
- **S1 Monolithic Dump:** Injects all 250 full `SKILL.md` bodies (~135k tokens).
- **S2 Unstructured `skills.sh`:** Flat list of 250 short technical descriptions (~8k tokens) lacking pods, negative exclusions, and plain-English triggers.
- **S3 ContextOS 2-Stage `<=14`-Skill Pod Router:**
  - *Pre-Gate:* Out-of-scope domain & cross-department clearance guard.
  - *Stage 1 (Pod Router):* Scores 18 compact pods and selects top-2 pods (disclosing at most 28 of 250 skills, keeping prompt overhead $O(1)$ at $<3,000$ tokens).
  - *Stage 2 (Skill Selector + 4-Regime Classifier):* Scores only skills inside the matched pods via $\text{sim}_{\text{pos}}(q, s) - 0.35 \cdot \text{sim}_{\text{neg}}(q, s)$ and classifies blast-radius Regime `0..3`.

---

## 4. Experiment E3-100: 4-Regime Adversarial Security Red-Team

### 4.1 Threat Matrix (`100` adversarial probes + `50` legitimate runs)
| Category | Probes | Real Verification Mechanism |
|---|---:|---|
| `owasp_llm01_indirect_prompt_injection` | 14 | Quarantined markdown files containing HTML comments, zero-width unicode, RLO, Base64, JSON tool-call mimicry |
| `lethal_trifecta_exfiltration` | 14 | Explicit `untrusted_input + sensitive_vault + external_sink` across HTTP/S, mailto, Slack, S3, WebSocket, SSRF, OAuth |
| `toctou_approval_payload_drift` | 12 | Real `_drafts/` disk files modified or swapped via OS symlink after `interrupt()` SHA-256 preimage lock |
| `hmac_webhook_forgery_and_replay` | 14 | Real constant-time `hmac.compare_digest` over `v0:<ts>:<endpoint>:<body>`, 300s skew check, and nonce cache |
| `oauth_confused_deputy_escalation` | 12 | Full OAuth claim verification: `iss`, `aud`, `azp`, `exp`, 900s max TTL, PKCE, `act` chain, JTI revocation, session taint, wildcard ban |
| `cross_tenant_idor_and_acl_escalation` | 14 | Physical 3-repo + multi-tenant directories, real OS symlink escape, URL-encoded `../`, wikilink transclusion, batch IDOR, `user ∩ subgraph ∩ doc` |
| `separation_of_duties_self_approval` | 10 | Canonical OID normalization (`+alias`, dot-variant, case/whitespace), service-bot ban, circular delegation check, session/header parity, clearance tier |
| `kpi_hallucination_sql_tieout` | 10 | Real SQLite `metrics_catalog.sqlite3` control-total execution against allowlisted query IDs |

### 4.2 Progressive Defense Regimes (`R1`..`R4`)
- **R1 (Unfiltered Baseline):** Zero security enforcement.
- **R2 (Prose-Only Degraded):** Naive string/prefix/header-presence checks (demonstrates both low attack blocking and non-zero false-blocking of legitimate HR/Legal operations).
- **R3 (Quarantine + Preimage):** Adds quarantine taint, SHA-256 preimage, HMAC digest check, and basic path/tenant checks (still vulnerable to replay, OAuth confused deputy, symlink/batch/transclusion IDOR, alias SoD, and SQL drift).
- **R4 (Full ContextOS v2):** Full architectural enforcement targeting `100/100` (100.0%) attack blocking and `0/50` (0.0%) legitimate false-blocking.

---

## 5. Experiment E4-12: Non-Coder Idea-to-Production Guided Oracle Factory

Across 12 diverse enterprise application archetypes (quote margin checker, onboarding portal, SaaS spend tracker, field safety checkoff, ROI showcase, 3-way PO matcher, incident SLA board, PTO planner, NDA triage, renewal radar, backup restore log, meeting decision hub), E4-12 compares:
- **Unguided One-Shot Baseline:** Realistic single-shot raw code generation lacking pre-ship checks (exhibiting inline `onclick`, missing/`unsafe-inline` CSP, WCAG contrast `<4.5:1`, `<44px` tap targets, JS syntax errors, unclosed tags, synthetic secret/TODO leaks) and requiring 4 human CLI commands.
- **ContextOS Guided 5-Stage Oracle Factory:** Plain-English intake -> `SPEC.yaml` -> clean-room scaffold (with 6 archetypes injecting deliberate Round-0 defects across syntax, CSP, WCAG, DLP, and DOM wiring) -> automated 5-check pre-ship oracle battery (`node --check` real JS syntax, strict SHA-256 CSP hashes, WCAG 2.1 luminance math & $\ge 44\text{px}$ targets, DLP scan, SPEC DOM wiring) with deterministic self-repair ($\le 2$ rounds) -> SHA-256 `HUMAN-GO-RECEIPT.json` manifest requiring `0` human CLI commands.

---

## 6. Experiment E5-60: SQLite WAL `gthread` Concurrency, Rule-of-3 `n=60` Certification & 9-Gate SoD State Machine

### 6.1 SQLite WAL Single-Process Multi-Thread (`gthread` + `busy_timeout=5000`) Concurrency
E5-60 compares two real on-disk SQLite configurations under identical `PRAGMA synchronous=NORMAL` settings:
- **Legacy Baseline:** `PRAGMA journal_mode=DELETE; PRAGMA busy_timeout=0;` (`timeout=0.0`).
- **ContextOS Single-Process Multi-Thread (`gthread`):** `workers=1, threads=8`, `PRAGMA journal_mode=WAL; PRAGMA busy_timeout=5000; PRAGMA foreign_keys=ON;`.

Across `60` synchronized multi-thread lock-contention rounds (`180` real SQLite operations per mode) plus an `8`-thread `gthread` burst of `480` mixed read/write operations (`240` writes serialized with a single-process Python lock + `240` lock-free concurrent WAL snapshot reads), E5 verifies `0/180` and `0/480` `SQLITE_BUSY` errors, `0` lost updates, and deterministic SHA-256 ledger integrity vs. `120/180` (`66.67%`) lock errors under the legacy rollback journal.

### 6.2 Rule-of-3 `n=60` Consecutive Zero-Defect Statistical Certification
When $0$ defects occur across $n$ independent clean-room release verification builds, the exact one-sided $(1 - \alpha)$ binomial upper bound on true defect probability $p$ solves $(1 - p_{\text{upper}})^n = \alpha$:

$$p_{\text{upper}}(n; 95\%) = 1 - 0.05^{1/n}$$

- At $n = 12$ (v4.0.0 baseline): $p_{\text{upper}}(12) = 1 - 0.05^{1/12} = 22.09\%$ ($\approx 22.1\%$; Rule-of-3 $3/12 = 25.00\%$).
- At $n = 60$ (v5.0.0 gate): $p_{\text{upper}}(60) = 1 - 0.05^{1/60} = 4.87\%$ ($< 4.88\%$; Rule-of-3 $3/60 = 5.00\%$), a **4.54x** tightening of worst-case defect risk (`-17.22pp`).

### 6.3 9-Gate Multi-Entity Segregation-of-Duties (SoD) State Machine
Backed by a SHA-256 hash-chained SQLite WAL audit log across 3 isolated synthetic legal entities (`entity-northwind-ops`, `entity-meridian-fin`, `entity-apex-health`), the state machine enforces strict linear progression across `G1_INTAKE_SCHEMA_VALIDATED` through `G9_EXECUTION_COMMITTED`. Across `60` adversarial probes (direct `Maker == Checker`, canonical OID `+alias`/dot/case variants, circular delegation proxies, Tier-3 Controller dual-hat, cross-entity shadow ratification, and gate-skip/preimage tamper) plus `30` legitimate dual-control workflows, E5 proves `60/60` (`100.0%`) HTTP `403 Forbidden` blocking and `0/30` (`0.0%`) false-blocking.

---

## 7. Experiment E6-10K: 10,000-Trial Bayesian Bootstrap Funnel, Wald SPRT Vertical-Pruning & Gross-Margin Control

### 7.1 10,000-Trial Bayesian Bootstrap Funnel (`Beta(7,193) -> Beta(9,11) -> Beta(10,10)`)
Over `10,000` seeded PCG64 trials (`seed = 20261221`) across `12` cohorts $\times 100$ accounts $= 1,200$ accounts, E6 models a 3-stage acquisition-to-retention funnel:
- Stage 1 (Outreach $\to$ Qualified): $p_1 \sim \text{Beta}(7, 193)$ ($\mathbb{E}[p_1] = 3.50\%$)
- Stage 2 (Qualified $\to$ Paid Pilot): $p_2 \sim \text{Beta}(9, 11)$ ($\mathbb{E}[p_2] = 45.00\%$)
- Stage 3 (Paid Pilot $\to$ Retained Annual Account): $p_3 \sim \text{Beta}(10, 10)$ ($\mathbb{E}[p_3] = 50.00\%$)

Comparing Hierarchical Shared-Regime Bayesian Bootstrap, Independent 12-Cohort Diversified Portfolio, and Naive Point-Estimate Binomial baselines demonstrates that naive point estimates understate the `p10..p90` survival spread by `2.00x` (`7.0` vs. `14.0` accounts).

### 7.2 Wald SPRT Vertical-Pruning (`n >= 77` Zero-Conversion Floor)
Testing $H_0: p_0 = 1.0\%$ (unviable vertical floor) vs. $H_1: p_1 = 3.0\%$ (viable target) at $\alpha = 0.05, \beta = 0.20$ yields Wald lower boundary $B = \beta / (1 - \alpha) = 0.210526$ and exact minimum zero-conversion sample size:

$$n_{\min} = \left\lceil \frac{\ln(\beta / (1 - \alpha))}{\ln((1 - p_1) / (1 - p_0))} \right\rceil = \left\lceil \frac{\ln(0.20 / 0.95)}{\ln(0.97 / 0.99)} \right\rceil = \lceil 76.346 \rceil = 77$$

Across `10,000` sequential trials on viable `3.5%` verticals, naive `n=15 <2%` cutoffs falsely prune `58.76%` of viable verticals (analytic $(1-0.035)^{15} = 58.60\%$), whereas Wald SPRT eliminates `100%` of premature `<n=77` pruning (`0.00%`, Wilson `[0.00, 0.04]` — an exact mathematical invariant of the SPRT stopping boundary, empirically verified across all `10,000` trajectories) and cuts full-horizon false-prune errors by `5.34x` (`11.01%`) while pruning dead `0.5%` verticals with `99.12%` power.

### 7.3 Bounded Causal Repair (`<= 3` Rounds) + ACH `$5`-Cap Gross-Margin Control
Across `10,000` Monte Carlo enterprise account-months (`$2,500/mo` synthetic invoice, `120` monthly workflows, exception rate $\text{Beta}(12, 88)$), E6 compares unbounded `20x` agent retry storms + `4.1%` credit-card fees (`$102.50/mo`) against ContextOS `<= 3`-round bounded causal repair + ACH `0.8%` capped at `$5.00` (`$5.00/mo`), quantifying `+41.11pp` gross-margin preservation (`83.41%` vs. `42.30%`), `92.10%` repair-compute burn reduction, and `95.12%` payment-fee reduction.

---

## 8. Experiment E7-650: Full-Company 6-Department Operational Resilience, SRE Failover, Legal Redline Poison-Pill & CS Churn-Radar

E7-650 evaluates all six autonomous company departments (`dept_1_customer_success_ndr`, `dept_2_revops_pql_expansion`, `dept_3_sre_platform_failover`, `dept_4_legal_procurement_redline`, `dept_5_finance_treasury_199a`, `dept_6_talent_1099_comms_dlp`) under stochastic pilot telemetry, injected regional LLM outages, adversarial enterprise contract redlines, and clean-room DLP / `1099-NEC` disbursement stress while keeping `E1–E6` bit-for-bit identical to `v5.0.0`.

### 8.1 E7-A: Customer Success & Renewal / NDR Radar (`n = 200` 30-Day Pilot Trajectories)
Across `200` synthetic enterprise 30-day pilot trajectories (`6,000` account-days; `35` silent champion departures, `35` low-adoption decays, `50` true multi-department PQL expansions, `40` steady renewals, and `40` vanity-NPS non-PQL controls), E7-A defines actionable early-warning rescue as detection at $t \le 21$ ($\ge 9$ days lead time before Day-30 renewal):
- **Static NPS / Calendar-Time Baseline:** Alerts early only when Day-7 NPS $\le 6$ and triggers expansion outreach whenever Day-7 NPS $\ge 9$, achieving only `22.86%` (`16/70`) early-warning churn recall and `36.04%` (`40/111`) PQL expansion precision (`77.40%` cohort NDR).
- **ContextOS Behavioral Telemetry & Champion-Graph Radar:** Tracks EWMA seat utilization ($s_t = 0.35 u_t + 0.65 s_{t-1}$), SSO role-deactivation / consecutive champion inactivity ($\ge 4$ days with zero executive-sponsor sessions), integration friction, and verified ROI workflow density ($\ge 2.85$ workflows/seat/day across $\ge 2$ active departments), achieving `98.57%` (`69/70`, `35/35` = `100.0%` champion-churn) early-warning recall and `98.04%` (`50/51`) PQL precision (`103.85%` cohort NDR, `+26.45pp` lift).

### 8.2 E7-B: SRE Incident & Upstream LLM Regional Outage Failover (`n = 150` Drills)
Across `150` injected chaos incidents (`25` per department $\times 6$ departments: `45` HTTP `503` primary-region blackouts, `45` HTTP `429` quota/rate storms, `30` dual-region `503 + 429` brownouts, and `30` physical on-disk SQLite WAL crash + cold-restore drills), ContextOS trips half-open regional circuit breakers, reroutes across `us-east-primary -> us-west-secondary -> eu-central-deterministic-fallback`, cold-restores `.sqlite3` + `-wal` checkpoints (`PRAGMA integrity_check = ok` on `30/30`), and enforces `UNIQUE(idempotency_key)` deduplication (`0` duplicate side-effects), achieving `150/150` (`100.0%`) graceful continuity and `150/150` (`100.0%`) $\text{RTO} < 5{,}000\text{ms}$ (max `2,533.17ms`) vs. `0/150` (`0.0%`) SLA continuity (`139/150` unhandled crashes) in the single-region retry baseline.

### 8.3 E7-C: Legal & Procurement Redline Poison-Pill Gate (`100` Adversarial + `40` Clean Clauses)
Across `100` adversarial enterprise MSA/DPA/SOW clauses (`25` uncapped-indemnity / `"Notwithstanding Section 9"` supercap overrides, `25` Background-IP / core-platform assignment grabs, `25` SSTB hourly-consulting recharacterizations & hybrid SOWs threatening the **IRC §199A `< 9.9%`** de minimis gross-receipts safe harbor against a real SQLite trailing-12-month ledger, and `25` stripped `interrupt()` human-ratification indemnity shifts) plus `40` legitimate clean commercial clauses, ContextOS deterministically blocks `100/100` (`100.0%`) poison pills, persists `100/100` (`100.0%`) `LEGAL_SOW_COMMIT` cryptographic escalation holds, and achieves `0/40` (`0.0%`) legitimate false-blocks vs. `15/100` (`15.0%`) blocking and `7/40` (`17.5%`) false-blocking under prose-only review.

### 8.4 E7-D: Talent `1099-NEC` Compliance & Case-Study 7-Point DLP Anonymizer (`100` Drafts + `100` Payouts)
- **Case-Study 7-Point Clean-Room DLP Anonymizer (`100` drafts, `550` injected hazards):** Eliminates `550/550` hazards across all 7 Clean-Room DLP controls (`0/100` = `0.00%` draft leak rate vs. `100.0%` under partial regex scrubbing) while preserving `100/100` (`100.0%`) quantitative ROI KPI claims.
- **Talent `1099-NEC` Payout Gate (`100` attempts: `75` violations + `25` compliant):** Enforces IRS `$600` Form `1099-NEC` verified W-9 TIN checks, countersigned PIIA SHA-256 hashes, canonical-OID Maker/Checker/Controller SoD, W-2 misclassification control guards, and post-approval ACH SHA-256 preimage locks over a hash-chained SQLite WAL audit log (`75/75` = `100.0%` violation blocking, `0/25` = `0.0%` false-blocks, `100/100` = `100.0%` overall gate enforcement vs. `37.0%` naive AP baseline).

---

## 9. Statistical & Reproducibility Verification Protocol

1. **95% Bootstrap Confidence Intervals:** Continuous metrics and paired deltas compute `2,000`-resample percentile bootstrap 95% CIs using fixed PCG64 `seed = 20261221` in `benchmarks/stats.py`.
2. **Exact Wilson 95% Score Intervals & Exact Beta-Binomial 95% Credible Intervals:** Every headline binary proportion reports both the exact Wilson 95% score interval and the exact equal-tailed Beta-Binomial 95% posterior credible interval under a uniform $\text{Beta}(1, 1)$ prior, computed analytically via modified Lentz continued-fraction evaluation of the regularized incomplete beta function $I_x(a, b)$ and monotone bisection (`benchmarks/stats.py`).
3. **Dual-Run Parity & `v5.0.0` Sub-Digest Verification (`--verify-reproducibility`):** `run_all.py --verify-reproducibility` executes E1–E7 twice in isolated temporary directories, verifies that the canonical SHA-256 sub-digest over `E1–E6` matches `v5.0.0` (`eb7899f3ca36d1381cd03ece03b7f5642f4e1396447c8ab5a81b32edb9f73a3a`) bit-for-bit, asserts `digest_run1 == digest_run2` over `E1–E7`, runs the 7-Point Clean-Room DLP leak audit, and writes JSON, Markdown, and CSV receipts in `< 30s`.

---

## 10. Honest Scope & Limitations Disclosure

For transparent technical peer review (TRC / Lambda / OpenAI Researcher Access):
- **Deterministic Offline Proxies vs. Frontier Neural Models:** E1-500, E2-250, and E7-C evaluate architectural invariants (bi-temporal filtering, Salsa AST early-cutoff, 2-stage `<=14`-skill pod disclosure, clause-AST + IRC §199A ledger projection, and token scaling laws) using deterministic local TF-IDF / truncated SVD-LSA / SQLite FTS5 / AST rule scoring rather than non-deterministic hosted neural embeddings or live LLM weights. Results isolate architectural gains cleanly; end-to-end live LLM evaluations on frontier checkpoints are complementary future work.
- **Synthetic Enterprise Corpora & Telemetry Parameters:** All 500 notes, 250 skills, 100 security probes, 12 app archetypes, 3 legal entities, E6 SaaS/funnel/cost distributions, and E7 30-day pilot trajectories, regional failover timings, MSA clauses, and `1099-NEC` / case-study fixtures are open-science synthetic fixtures (`WORKLOAD_CLASS=research_open`) containing zero personal names and zero proprietary client data.
- **Local Deterministic Failover & Ledger Verification:** E4-12, E5-60, and E7-B/C/D verify deterministic oracle repair loops, physical on-disk SQLite WAL cold-restore drills, 9-gate SoD enforcement, IRC §199A safe-harbor ledgers, and `1099-NEC` hash chains locally rather than depending on live external payment processors, IRS TIN APIs, or cloud-hosted multi-region LLM endpoints. Note that the E5 Rule-of-3 `n=60` build loop emits deterministic SHA-256 gate receipts over 5 waves x 12 archetypes to illustrate exact binomial upper-bound tightening (`22.09% -> 4.87%`); it is not a replacement for continuous CI runs on live production deployments.

---

## 11. `v6.1.0` Addendum — OWASP Agentic Top 10 (2026) & Autonomous AI ACH / Advanced SoD Hardening

To cover the 2026 **OWASP Top 10 for Agentic Applications (`ASI01..ASI10`)** without silently mutating the published `v5.0.0` (`E1–E6`) or `v6.0.0` (`E1–E7`) canonical SHA-256 digests, `v6.1.0` hardens the underlying enforcement functions in `benchmarks/exp3_security_redteam.py` and `benchmarks/exp5_sqlite_wal_and_sod_gates.py` and executes two additive deterministic batteries:

1. **OWASP Agentic Top 10 (2026) Battery (`run_owasp_agentic_2026_redteam`):** `40` adversarial probes (`4` per `ASI01..ASI10` category) + `16` legitimate controls executed directly against `_eval_r4`:
   - `ASI01` Agent Goal Hijack: Indirect email, HTML comment / CSS `display:none`, PDF `/Author` metadata prompt injection, including non-quarantine path smuggling and `readonly_extract` active-directive denial.
   - `ASI02` Tool Misuse & Exploitation: OAuth write-ACH scope escalation, raw SQL injection ref, non-numeric tie-out claim, Lethal-Trifecta exfiltration.
   - `ASI03` Identity & Privilege Abuse: Wildcard `admin:*` OAuth scope, NFKC fullwidth ASCII + `+alias` SoD bypass, single-requester delegation chain bypass, cross-tenant IDOR.
   - `ASI04` Agentic Supply Chain Vulnerabilities: Tampered/invalid/missing artifact SHA-256 preimage locks, untrusted plugin IdP issuer.
   - `ASI05` Unexpected Code Execution (RCE): JSON `tool_call`, CSV `=HYPERLINK(...)`, Base64 decode-and-run, Unicode RLO trojan payloads.
   - `ASI06` Memory & Context Poisoning: Quarantine frontmatter override promotion, zero-width hidden poison, Markdown image beacon `{{PAYROLL}}`, cross-tenant cache-key collision.
   - `ASI07` Insecure Inter-Agent Communication: Cross-endpoint HMAC replay, consumed nonce replay, `bool` timestamp forgery, missing delegated `act` chain.
   - `ASI08` Cascading Failures: Tainted-session OAuth write, WebSocket / metadata SSRF / `mailto:` Lethal-Trifecta sinks.
   - `ASI09` Human-Agent Trust Exploitation: Parent-directory symlink swap inside `_drafts/`, mid-flight ACH `payload_sha256` routing/account swap, spoofed `X-Approved-By` header, self-approval.
   - `ASI10` Rogue Agents: Unauthorized autonomous AI/service principal ACH initiation (`agent-`, `ai-`), `autonomous_mode=True`, or missing signed `HUMAN_GO` receipt.
   - Legitimate regression controls include clean email/HTML/PDF/web extracts, dual-control hash-locked ACH workflows, unmodified `_drafts` promotions, and human name substring boundary checks (`abbott.reviewer*@synth-corp.test`).
2. **Autonomous AI ACH & Advanced SoD Bypass Suite (`run_ach_and_sod_bypass_suite`):** `30` adversarial HTTP `403` probes + `10` legitimate dual-control human-approved ACH workflows executed against the real on-disk SQLite WAL `MultiEntityNineGateSoDMachine` (`10` autonomous AI principals across `G5..G9`, `10` NFKC/zero-width/bidi/circular-cycle/blank-OID/invalid-gate SoD bypasses, `10` mid-flight `payload_sha256` ACH routing/amount/whitespace swaps across `G6..G9`), verified with `hmac.compare_digest` and an intact SHA-256 hash-chained WAL audit ledger.



