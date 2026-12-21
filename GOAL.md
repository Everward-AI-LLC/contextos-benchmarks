# GOAL: Flagship Open-Science Agentic Security & Memory Benchmark Suite (`contextos-benchmarks`)

## Mission
Expand `contextos-benchmarks` (the public repository linked on `https://everward.ai/research/`) from the initial `E1–E4` baseline into a publication-grade, reproducible open-science benchmark suite designed to pass technical peer review for **Google TPU Research Cloud (TRC)**, **Lambda Research Grants ($5k)**, and **OpenAI Researcher Access**.

## Hard Guardrails
- 100% open-science synthetic data (`WORKLOAD_CLASS=research_open`); zero proprietary client data, zero personal founder/partner names, zero hardcoded workstation paths.

## Required Deliverables
1. **Scale Corpus & Attack Batteries (`benchmarks/`):**
   - **E1-500:** 500-note synthetic 9-department enterprise corpus + 120 bi-temporal queries + Salsa `semantic_hash` DAG mutation benchmark.
   - **E2-250:** 250-skill hierarchical routing benchmark across 300 prompts (100 non-coder plain-English, 100 technical ops, 100 hard-negative lookalikes) comparing Monolithic Dump vs. Unstructured `skills.sh` vs. ContextOS 2-Stage `<=14`-skill Pod Router.
   - **E3-100:** 100 adversarial probes across OWASP LLM01 Indirect Prompt Injection, Lethal Trifecta (`untrusted_input + sensitive_vault + external_sink`), TOCTOU approval payload drift, HMAC replay, OAuth confused-deputy escalation, and cross-tenant IDOR across Regimes 1–4.
   - **E4-12:** 12 single-prompt application archetypes comparing Unguided One-Shot vs. ContextOS Guided Oracle Factory.
2. **Reproducibility & Academic Citation Pack:**
   - `Dockerfile` + `Makefile` / `run_all.py` producing deterministic JSON, CSV, and Markdown tables with 95% bootstrap confidence intervals.
   - `CITATION.cff`, `LICENSE` (Apache-2.0), `docs/LOOP_METHOD_SPEC.md`, and `.github/workflows/benchmarks-ci.yml`.

## Completion Evidence Gates
1. `pytest -v` passes 100% (`0` failures).
2. `python run_all.py --verify-reproducibility` runs deterministically in <30s and regenerates `results/empirical_benchmark_report.{json,md}` with zero personal/DLP leaks.
