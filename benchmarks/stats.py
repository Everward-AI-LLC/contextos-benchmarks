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
    if total < 0:
        raise ValueError(f"total must be >= 0, got {total}")
    if total == 0:
        if successes != 0:
            raise ValueError(f"successes ({successes}) cannot be non-zero when total is 0")
        return [0.0, 0.0]
    if successes < 0 or successes > total:
        raise ValueError(f"successes must satisfy 0 <= successes <= total ({total}), got {successes}")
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


def _betacf(a: float, b: float, x: float) -> float:
    """Evaluate continued fraction for regularized incomplete beta I_x(a, b) via modified Lentz method."""
    max_iter = 200
    eps = 3.0e-12
    fpmin = 1.0e-300

    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d

    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c

        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def regularized_incomplete_beta(x: float, a: float, b: float) -> float:
    """Compute exact regularized incomplete beta function I_x(a, b) = CDF of Beta(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def beta_ppf(q: float, a: float, b: float, *, tol: float = 1.0e-11) -> float:
    """Compute exact quantile (inverse CDF) of Beta(a, b) via monotone bisection."""
    if q <= 0.0:
        return 0.0
    if q >= 1.0:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if regularized_incomplete_beta(mid, a, b) < q:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return 0.5 * (lo + hi)


def beta_binomial_ci_95(
    successes: int,
    total: int,
    *,
    alpha_prior: float = 1.0,
    beta_prior: float = 1.0,
    confidence: float = 0.95,
    scale: float = 100.0,
    decimals: int = 2,
) -> list[float]:
    """Compute exact equal-tailed Bayesian Beta-Binomial posterior credible interval.

    Under conjugate prior Beta(alpha_prior, beta_prior) and observed (successes, total),
    the posterior is Beta(alpha_prior + successes, beta_prior + total - successes).
    """
    if total < 0:
        raise ValueError(f"total must be >= 0, got {total}")
    if total == 0:
        if successes != 0:
            raise ValueError(f"successes ({successes}) cannot be non-zero when total is 0")
        return [0.0, 0.0]
    if successes < 0 or successes > total:
        raise ValueError(f"successes must satisfy 0 <= successes <= total ({total}), got {successes}")
    if alpha_prior <= 0.0 or beta_prior <= 0.0:
        raise ValueError(f"Beta priors must be > 0, got alpha={alpha_prior}, beta={beta_prior}")
    if not (0.0 < confidence < 1.0):
        raise ValueError(f"confidence must be in (0, 1), got {confidence}")
    a_post = alpha_prior + successes
    b_post = beta_prior + (total - successes)
    tail = (1.0 - confidence) / 2.0
    lo = beta_ppf(tail, a_post, b_post) * scale
    hi = beta_ppf(1.0 - tail, a_post, b_post) * scale
    return [round(lo, decimals), round(hi, decimals)]


def exact_zero_defect_upper_bound(
    n: int,
    *,
    confidence: float = 0.95,
    scale: float = 100.0,
    decimals: int = 2,
) -> float:
    """Compute exact one-sided binomial upper defect bound given 0 defects in n trials.

    Solves (1 - p_upper)^n = 1 - confidence => p_upper = 1 - (1 - confidence)^(1/n).
    For confidence=0.95:
      - n = 12 -> 22.09% (approx 22.1%; Rule-of-3 gives 25.00%)
      - n = 60 ->  4.87% (< 4.88%; Rule-of-3 gives 5.00%)
    """
    if not (0.0 < confidence < 1.0):
        raise ValueError(f"confidence must be in (0, 1), got {confidence}")
    if n < 0:
        raise ValueError(f"n must be >= 0, got {n}")
    if n == 0:
        return round(1.0 * scale, decimals)
    p_upper = 1.0 - ((1.0 - confidence) ** (1.0 / n))
    return round(p_upper * scale, decimals)

