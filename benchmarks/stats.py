"""Deterministic statistical utilities: 95% bootstrap CIs, Wilson intervals, paired deltas.

All resampling uses an explicit seeded `numpy.random.Generator` (PCG64) so every
reported confidence interval is bit-for-bit reproducible across runs and platforms.
"""

from __future__ import annotations

import math
from typing import Sequence

import numpy as np

from benchmarks import DEFAULT_BOOTSTRAP_RESAMPLES, DEFAULT_BOOTSTRAP_SEED


def bootstrap_ci(
    values: Sequence[float | int | bool],
    *,
    n_resamples: int = DEFAULT_BOOTSTRAP_RESAMPLES,
    alpha: float = 0.05,
    seed: int = DEFAULT_BOOTSTRAP_SEED,
    scale: float = 1.0,
    decimals: int = 2,
) -> dict[str, float | int]:
    """Compute deterministic percentile bootstrap 95% confidence interval for the mean."""
    arr = np.asarray([float(v) for v in values], dtype=np.float64) * scale
    n = int(arr.size)
    if n == 0:
        return {
            "mean": 0.0,
            "ci_low": 0.0,
            "ci_high": 0.0,
            "std_err": 0.0,
            "n": 0,
            "n_resamples": n_resamples,
            "seed": seed,
        }

    mean_val = float(np.mean(arr))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_resamples, n))
    boot_means = arr[idx].mean(axis=1)
    low_q = 100.0 * (alpha / 2.0)
    high_q = 100.0 * (1.0 - alpha / 2.0)
    ci_low, ci_high = np.percentile(boot_means, [low_q, high_q])
    std_err = float(np.std(boot_means, ddof=1))

    return {
        "mean": round(mean_val, decimals),
        "ci_low": round(float(ci_low), decimals),
        "ci_high": round(float(ci_high), decimals),
        "std_err": round(std_err, decimals + 1),
        "n": n,
        "n_resamples": n_resamples,
        "seed": seed,
    }


def wilson_ci_95(successes: int, total: int, *, scale: float = 100.0, decimals: int = 2) -> list[float]:
    """Compute 95% Wilson score interval for binomial proportions (informative at 0% and 100%)."""
    if total <= 0:
        return [0.0, 0.0]
    z = 1.959963984540054
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    half = (z / denom) * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)
    lo = max(0.0, center - half) * scale
    hi = min(1.0, center + half) * scale
    return [round(lo, decimals), round(hi, decimals)]


def paired_bootstrap_diff_ci(
    candidate_values: Sequence[float | int | bool],
    baseline_values: Sequence[float | int | bool],
    *,
    n_resamples: int = DEFAULT_BOOTSTRAP_RESAMPLES,
    alpha: float = 0.05,
    seed: int = DEFAULT_BOOTSTRAP_SEED,
    scale: float = 1.0,
    decimals: int = 2,
) -> dict[str, float | int]:
    """Compute paired bootstrap 95% CI for (candidate - baseline) across aligned items."""
    cand = np.asarray([float(v) for v in candidate_values], dtype=np.float64) * scale
    base = np.asarray([float(v) for v in baseline_values], dtype=np.float64) * scale
    if cand.size != base.size:
        raise ValueError(f"Paired arrays must match in length: {cand.size} != {base.size}")
    diffs = cand - base
    res = bootstrap_ci(diffs, n_resamples=n_resamples, alpha=alpha, seed=seed, scale=1.0, decimals=decimals)
    return {
        "delta_mean": res["mean"],
        "ci_low": res["ci_low"],
        "ci_high": res["ci_high"],
        "n": res["n"],
    }


def format_ci(mean: float, ci_low: float, ci_high: float, suffix: str = "%", decimals: int = 2) -> str:
    """Format point estimate and 95% CI concisely for Markdown tables."""
    fmt = f"{{:.{decimals}f}}"
    return f"{fmt.format(mean)}{suffix} [{fmt.format(ci_low)}, {fmt.format(ci_high)}]"
