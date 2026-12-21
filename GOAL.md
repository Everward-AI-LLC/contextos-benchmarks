# GOAL: Flagship Open-Science Agentic Security, Governance & Operational Resilience Benchmark Suite (`contextos-benchmarks` `v6.0.0`)

## Mission
Expand `contextos-benchmarks` (the public repository linked on `https://everward.ai/research/`) from the initial `E1–E4` and `v5.0.0` (`E1–E6`) baselines into the `v6.0.0` (`E1–E7`) publication-grade, reproducible open-science benchmark suite designed to pass technical peer review for **Google TPU Research Cloud (TRC)**, **Lambda Research Grants ($5k)**, and **OpenAI Researcher Access**.

## Hard Guardrails
- 100% open-science synthetic data (`WORKLOAD_CLASS=research_open`); 7-Point Clean-Room DLP enforced: zero proprietary client data, zero personal founder/partner names, zero hardcoded workstation paths, deterministic PCG64 `seed = 20261221`.

## Required Deliverables
1. **Scale Corpus, Statistical, Concurrency & Multi-Department Chaos Batteries (`benchmarks/`):**
   - **E1-500:** 500-note synthetic 9-department enterprise corpus + 120 bi-temporal queries + Salsa `semantic_hash` DAG mutation benchmark.
   - **E2-250:** 250-skill hierarchical routing benchmark across 300 prompts (100 non-coder plain-English, 100 technical ops, 100 hard-negative lookalikes) comparing Monolithic Dump vs. Unstructured `skills.sh` vs. ContextOS 2-Stage `<=14`-skill Pod Router.
   - **E3-100:** 100 adversarial probes across OWASP LLM01 Indirect Prompt Injection, Lethal Trifecta (`untrusted_input + sensitive_vault + external_sink`), TOCTOU approval payload drift, HMAC replay, OAuth confused-deputy escalation, and cross-tenant IDOR across Regimes 1–4.
   - **E4-12:** 12 single-prompt application archetypes comparing Unguided One-Shot vs. ContextOS Guided Oracle Factory.
   - **E5-60:** SQLite WAL `gthread` (`busy_timeout=5000`) concurrency, Rule-of-3 `n=60` zero-defect certification (`<4.88%` upper defect bound), and 9-Gate Multi-Entity Segregation-of-Duties state machine.
   - **E6-10K:** 10,000-trial Bayesian Bootstrap 12-cohort survival funnel, Wald SPRT `n >= 77` vertical-pruning floor, and `<= 3`-round bounded causal repair + ACH `$5`-cap gross-margin benchmark.
   - **E7-650:** Full-company 6-department operational resilience benchmark keeping E1–E6 bit-exact and evaluating E7-A Customer Success Churn/PQL NDR Radar (`200` 30-day pilot trajectories), E7-B SRE HTTP 503/429 Regional Failover & WAL Cold-Restore (`150` drills, `RTO < 5,000ms`), E7-C Legal Redline Poison-Pill & IRC 199A `<9.9%` Safe-Harbor Gate (`100` adversarial clauses + `40` clean clauses -> `LEGAL_SOW_COMMIT`), and E7-D Talent `1099-NEC` W-9/PIIA/SoD Gate & Case-Study 7-Point DLP Anonymizer (`100` drafts + `100` payout attempts).
2. **Reproducibility & Academic Citation Pack:**
   - `Dockerfile` + `Makefile` / `run_all.py` producing deterministic JSON, CSV, and Markdown tables with 95% bootstrap CIs, exact Wilson 95% score intervals, and exact Beta-Binomial 95% credible intervals.
   - `CITATION.cff`, `LICENSE` (Apache-2.0), `docs/LOOP_METHOD_SPEC.md`, and `.github/workflows/benchmarks-ci.yml`.

## Completion Evidence Gates
1. `pytest -v` passes 100% (`0` failures), verifying E1–E6 `v5.0.0` bit-exact parity, E7 dual-run reproducibility, and `0` DLP hits.
2. `python run_all.py --verify-reproducibility` runs deterministically in `<30s` and regenerates `results/empirical_benchmark_report.{json,md}` and `README.md` (`v6.0.0`) with zero personal/DLP leaks.
