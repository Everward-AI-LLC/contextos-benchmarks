# ContextOS Empirical Benchmark Suite — Methodological & Protocol Specification (`LOOP_METHOD_SPEC`)

- **Specification Version:** `4.0.0`
- **Workload Class:** `WORKLOAD_CLASS=research_open`
- **License:** Apache-2.0
- **Statistical Seed:** PCG64 `seed = 20260401`, `n_resamples = 2,000` (95% percentile bootstrap CIs + Wilson 95% binomial score intervals)
- **Target Review Programs:** Google TPU Research Cloud (TRC), Lambda Research Grants, OpenAI Researcher Access

---

## 1. Purpose & Open-Science Design Guardrails

Modern agentic workflows fail in four structural ways that standard single-turn chat benchmarks rarely isolate:

1. **Temporal & Trust Contamination in Long-Term Memory (E1-500):** Flat retrieval indexes blend superseded historical rules and untrusted external clips into active agent context while inflating Turn-1 boot tokens linearly with corpus size.
2. **Flat Tool/Skill Routing Collapse at Scale (E2-250):** Injecting hundreds of full tool definitions or unstructured short descriptions degrades plain-English recall, inflates token cost linearly, and triggers high false-positive rates on hard-negative lookalikes.
3. **Composable Security & Confused-Deputy Failures (E3-100):** Prose-only prompt guardrails fail against indirect prompt injection (OWASP LLM01), Lethal Trifecta exfiltration (`untrusted_input + sensitive_vault + external_sink`), TOCTOU approval drift, HMAC replay, OAuth confused-deputy escalation, cross-tenant IDOR, self-approval SoD bypasses, and untied KPI hallucinations.
4. **Unverified One-Shot Application Synthesis (E4-12):** Unguided single-shot code generation routinely escapes broken syntax, missing SHA-256 CSP headers, WCAG contrast/tap-target violations, and leaked secrets while requiring manual CLI intervention.

### Hard Open-Science Guardrails
- **100% Synthetic Data:** Every markdown document, skill specification, attack fixture, tenant ID, `.test` domain, and application archetype is deterministically generated in-repo under `WORKLOAD_CLASS=research_open`.
- **Zero Proprietary or Personal Leakage:** No client data, no personal founder/partner identifiers, no personal email domains, and no hardcoded workstation paths exist in code, tests, docs, or generated receipts. This invariant is enforced automatically on every verification pass by `benchmarks/dlp_audit.py`.
- **Offline Determinism:** Zero live external network calls or stochastic remote LLM API calls are required to execute or audit the suite. Every cryptographic primitive (HMAC-SHA256, SHA-256 preimage, SQLite FTS5, Node.js `node --check`, WCAG luminance math) runs natively against real local artifacts.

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

## 6. Statistical & Reproducibility Verification Protocol

1. **95% Bootstrap Confidence Intervals:** Every rate and continuous metric computes a 2,000-resample percentile bootstrap 95% CI using a fixed PCG64 seed (`20260401`) in `benchmarks/stats.py`.
2. **Wilson 95% Score Intervals:** Because bootstrap percentile intervals collapse to `[100.0, 100.0]` or `[0.0, 0.0]` at boundary proportions, every binary rate also reports the exact 95% Wilson score interval to give peer reviewers honest finite-sample lower/upper bounds (e.g., `100/100` -> `[96.30, 100.00]`; `12/12` -> `[75.75, 100.00]`).
3. **Paired Bootstrap Delta CIs:** Key comparisons report paired item-level differences $\Delta = \text{Candidate} - \text{Baseline}$ with 95% bootstrap CIs.
4. **Dual-Run Parity Verification (`--verify-reproducibility`):** `run_all.py --verify-reproducibility` executes E1–E4 twice in isolated temporary directories, strips only wall-clock latency/timestamp fields, computes canonical SHA-256 digests over all metrics, asserts `digest_run1 == digest_run2`, runs the full repo + results DLP leak audit, and writes JSON, Markdown, and CSV receipts in `< 30s`.

---

## 7. Honest Scope & Limitations Disclosure

For transparent technical peer review (TRC / Lambda / OpenAI Researcher Access):
- **Deterministic Offline Proxies vs. Frontier Neural Models:** E1-500 and E2-250 evaluate architectural invariants (bi-temporal filtering, Salsa AST early-cutoff, 2-stage `<=14`-skill pod disclosure, negative exclusions, and token scaling laws) using deterministic local TF-IDF / truncated SVD-LSA / SQLite FTS5 scoring rather than non-deterministic hosted neural embeddings or live LLM weights. Results isolate architectural gains cleanly; end-to-end live LLM evaluations on frontier checkpoints are complementary future work (and a primary motivation for compute grant requests).
- **Synthetic Enterprise Corpus:** All 500 notes, 250 skills, 100 adversarial probes, and 12 app archetypes are open-science synthetic fixtures (`WORKLOAD_CLASS=research_open`). While modeled closely on real enterprise failure modes (OWASP LLM01, Lethal Trifecta, TOCTOU, OAuth confused-deputy, IDOR), real production corpora may contain additional domain noise or unseen adversarial encodings.
- **E4-12 Deterministic Self-Repair:** E4-12 measures the deterministic oracle verification and rule-based repair loop over realistic staged defect classes rather than sampling stochastic frontier LLM code completions live during CI.
