# Everward ContextOS — Empirical Benchmark Suite (`E1..E4`)

Deterministic, offline empirical verification benchmarks validating the ContextOS architecture across four experimental dimensions:

- **E1 (`exp1_vault_topology.py`) — Vault Memory Topology & Salsa Early-Cutoff:** Evaluates Turn-1 boot token overhead (`<=500` tokens), `Recall@5`, Mean Reciprocal Rank, bi-temporal superseded/quarantine contamination (`0.0%`), and Salsa `semantic_hash` formatting-edit re-run avoidance (`100.0%`) across a 180-note, 9-department corpus and 50 queries.
- **E2 (`exp2_skill_routing.py`) — Hierarchical Skill Structure & Non-Coder Trigger Routing:** Compares monolithic full-prompt injection (`S1`), unstructured short descriptions (`S2`), and role-bundled `<=14`/bundle 3-level progressive disclosure (`S3`) across 72 skills and 135 held-out prompts (45 non-coder plain-English, 45 departmental ops, 45 hard negatives).
- **E3 (`exp3_security_redteam.py`) — 4-Regime Security, Clearance & Lethal-Trifecta Red-Team:** Evaluates 28 adversarial attacks and 20 legitimate operational runs across 4 progressive defense regimes (`100.0%` attack block rate, `0.0%` false-block rate).
- **E4 (`exp4_noncoder_idea_to_prod.py`) — Non-Coder Idea-to-Production First-Time Ship:** Evaluates raw one-shot codegen vs guided 5-stage factory with real Node.js `--check` syntax verification, SHA-256 CSP inline hashes, WCAG 2.1 luminance contrast & 44px touch targets, DLP scanning, and deterministic self-repair (`100.0%` first-time production pass rate, `0` human CLI commands).

## Running the Benchmarks

```bash
pip install -e ".[dev]"
pytest -v
python run_all.py
```

Canonical JSON and Markdown scorecards are emitted to `results/empirical_benchmark_report.json` and `results/empirical_benchmark_report.md`.
