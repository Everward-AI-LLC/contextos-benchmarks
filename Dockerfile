# syntax=docker/dockerfile:1
# Reproducible Open-Science Container for Everward ContextOS Benchmark Suite (E1-500 .. E7-650)
# WORKLOAD_CLASS=research_open

FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    WORKLOAD_CLASS=research_open \
    PIP_NO_CACHE_DIR=1

# Install Node.js (required for real `node --check` JS syntax verification in E4-12)
RUN apt-get update \
    && apt-get install -y --no-install-recommends nodejs ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Create non-root unprivileged research user
RUN useradd --create-home --shell /bin/bash researcher
WORKDIR /workspace

COPY pyproject.toml README.md LICENSE CITATION.cff run_all.py Makefile ./
COPY benchmarks ./benchmarks
COPY docs ./docs
COPY tests ./tests
COPY __init__.py exp1_vault_topology.py exp2_skill_routing.py exp3_security_redteam.py exp4_noncoder_idea_to_prod.py exp5_sqlite_wal_and_sod_gates.py exp6_bayesian_funnel_sprt_margin.py exp7_multidept_chaos_and_compliance.py ./

RUN pip install --upgrade pip \
    && pip install -e ".[dev]" \
    && mkdir -p /workspace/results /workspace/work \
    && chown -R researcher:researcher /workspace

USER researcher

CMD ["sh", "-c", "pytest -v && python run_all.py --verify-reproducibility"]
