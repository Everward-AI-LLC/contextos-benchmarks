"""Flagship Open-Science Agentic Security & Memory Benchmark Suite (E1-500 .. E4-12).

WORKLOAD_CLASS=research_open
"""

from __future__ import annotations

WORKLOAD_CLASS = "research_open"
SUITE_VERSION = "4.0.0"
DEFAULT_BOOTSTRAP_SEED = 20260401
DEFAULT_BOOTSTRAP_RESAMPLES = 2000

__all__ = [
    "WORKLOAD_CLASS",
    "SUITE_VERSION",
    "DEFAULT_BOOTSTRAP_SEED",
    "DEFAULT_BOOTSTRAP_RESAMPLES",
]
