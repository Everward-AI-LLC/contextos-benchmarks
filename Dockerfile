# syntax=docker/dockerfile:1
# Multi-Stage Hardened Open-Science Container for Everward ContextOS Benchmark Suite (E1-500 .. E7-650 + Agentic-2026)
# WORKLOAD_CLASS=research_open | Non-root UID/GID 10001 | Zero build args or embedded secrets

# ------------------------------------------------------------------------------
# Stage 1: Clean dependency & wheel builder
# ------------------------------------------------------------------------------
FROM python:3.12-slim-bookworm AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY pyproject.toml README.md LICENSE CITATION.cff ./
COPY benchmarks ./benchmarks
COPY __init__.py exp1_vault_topology.py exp2_skill_routing.py exp3_security_redteam.py exp4_noncoder_idea_to_prod.py exp5_sqlite_wal_and_sod_gates.py exp6_bayesian_funnel_sprt_margin.py exp7_multidept_chaos_and_compliance.py ./

RUN pip install --no-cache-dir ".[dev]"

# ------------------------------------------------------------------------------
# Stage 2: Minimal non-root reproducible runtime
# ------------------------------------------------------------------------------
FROM python:3.12-slim-bookworm AS runtime

LABEL org.opencontainers.image.title="Everward ContextOS Open-Science Benchmark Suite" \
      org.opencontainers.image.version="6.1.0" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.source="https://github.com/Everward-AI-LLC/contextos-benchmarks" \
      org.opencontainers.image.description="Deterministic offline open-science benchmarks (E1-E7 + OWASP Agentic Top 10 2026)"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    WORKLOAD_CLASS=research_open \
    HOME=/var/lib/researcher \
    TMPDIR=/tmp \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH="/workspace"

# Install Node.js (required for real `node --check` JS syntax verification in E4-12)
RUN apt-get update \
    && apt-get install -y --no-install-recommends nodejs ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 researcher \
    && useradd --uid 10001 --gid 10001 --create-home --home-dir /var/lib/researcher --shell /usr/sbin/nologin researcher

COPY --from=builder /opt/venv /opt/venv

WORKDIR /workspace

# Keep application code, docs, tests, and metadata root-owned (read-only to UID 10001)
COPY --chown=root:root pyproject.toml README.md LICENSE CITATION.cff run_all.py Makefile ./
COPY --chown=root:root benchmarks ./benchmarks
COPY --chown=root:root docs ./docs
COPY --chown=root:root tests ./tests
COPY --chown=root:root .zenodo.json Dockerfile .dockerignore ./
COPY --chown=root:root .github/workflows/benchmarks-ci.yml ./.github/workflows/
COPY --chown=root:root results/empirical_benchmark_report.json ./results/
COPY --chown=root:root packages/contextos-verify-mcp ./packages/contextos-verify-mcp
COPY --chown=root:root __init__.py exp1_vault_topology.py exp2_skill_routing.py exp3_security_redteam.py exp4_noncoder_idea_to_prod.py exp5_sqlite_wal_and_sod_gates.py exp6_bayesian_funnel_sprt_margin.py exp7_multidept_chaos_and_compliance.py ./

# Grant write access strictly to ephemeral output/scratch directories
RUN mkdir -p /workspace/results /workspace/work \
    && chmod -R a+rX,go-w /workspace \
    && chown 10001:10001 /workspace/results /workspace/results/empirical_benchmark_report.json /workspace/work

USER 10001:10001

CMD ["sh", "-c", "pytest -v --basetemp=/tmp/everward-bench-pytest && python run_all.py --verify-reproducibility --work-dir=/workspace/work --results-dir=/workspace/results"]
