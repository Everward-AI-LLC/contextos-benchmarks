"""Experiment E6-10K: 10,000-Trial Bayesian Bootstrap Funnel, Wald SPRT & Bounded Repair Gross-Margin Benchmark.

WORKLOAD_CLASS=research_open (100% synthetic open-science statistical & unit-economics models; PCG64 deterministic).

Executes three deterministic 10,000-trial statistical & operational economics benchmarks:
  1. 10,000-Trial Bayesian Bootstrap Funnel (`Beta(7,193) -> Beta(9,11) -> Beta(10,10)`):
     - Evaluates 12-cohort, 1,200-account (12 x 100) survival distributions (`p10 / p50 / p90`
       and 95% credible intervals) across:
         (a) Hierarchical Bayesian Shared-Regime Funnel (full epistemic + binomial variance)
         (b) Independent 12-Cohort Diversified Bayesian Funnel
         (c) Naive Point-Estimate Binomial Baseline (demonstrating tail-risk underestimation)
  2. Wald Sequential Probability Ratio Test (SPRT) Vertical-Pruning Benchmark:
     - Exact Wald SPRT (`H0: p0=1.0%` dead floor vs `H1: p1=3.0%` viable target, `alpha=0.05`,
       `beta=0.20`) proving minimum zero-conversion pruning sample size `n >= 77`
       (`ceil(ln(0.20 / 0.95) / ln(0.97 / 0.99)) = 77`).
     - Verifies over 10,000 sequential trials that enforcing the exact SPRT lower boundary
       (`n >= 77` minimum sample invariant) eliminates 100% of premature early-stop pruning at
       `n < 77` and cuts viable-vertical full-horizon false-prune errors by 5.34x compared to naive
       `n = 15, <2%` cutoffs (analytic `(1 - 0.035)^15 = 58.60%` false-prune error on viable 3.5%
       verticals; simulated 58.76% vs 11.01%).
  3. Bounded Causal Repair (`<= 3` Rounds) + ACH `$5`-Cap Gross-Margin Benchmark:
     - Quantifies over 10,000 Monte Carlo account-months (`$2,500/mo` synthetic enterprise invoice)
       the gross-margin preservation of `<= 3`-round bounded causal repair + ACH `$5`-cap
       (`min(0.8% * invoice, $5.00)`) vs unbounded `20x` agent retry storms + `4.1%` credit-card
       fee margin erosion, with exact attribution and multi-tier invoice sensitivity.
"""

from __future__ import annotations

import json
import math
from typing import Any

import numpy as np

from benchmarks import DEFAULT_BOOTSTRAP_SEED, WORKLOAD_CLASS
from benchmarks.stats import beta_binomial_ci_95, beta_ppf, wilson_ci_95

DEFAULT_N_TRIALS = 10_000
COHORTS_COUNT = 12
ACCOUNTS_PER_COHORT = 100
TOTAL_ACCOUNTS = COHORTS_COUNT * ACCOUNTS_PER_COHORT


def _summarize_distribution(values: np.ndarray, *, decimals: int = 2) -> dict[str, float]:
    """Return p10/p50/p90, mean, std, and 95% interval (p2.5..p97.5) for a Monte Carlo vector."""
    p2_5, p10, p50, p90, p97_5 = np.percentile(values, [2.5, 10.0, 50.0, 90.0, 97.5])
    return {
        "mean": round(float(np.mean(values)), decimals),
        "std": round(float(np.std(values, ddof=1)), decimals),
        "p10": round(float(p10), decimals),
        "p50": round(float(p50), decimals),
        "p90": round(float(p90), decimals),
        "ci95_low": round(float(p2_5), decimals),
        "ci95_high": round(float(p97_5), decimals),
        "p10_to_p90_spread": round(float(p90 - p10), decimals),
    }


def _exact_beta_summary(alpha: float, beta: float, *, scale: float = 100.0, decimals: int = 2) -> dict[str, Any]:
    """Exact analytic moments and quantiles of Beta(alpha, beta)."""
    mean_val = alpha / (alpha + beta)
    return {
        "alpha": alpha,
        "beta": beta,
        "mean_pct": round(mean_val * scale, decimals),
        "p10_pct": round(beta_ppf(0.10, alpha, beta) * scale, decimals),
        "p50_pct": round(beta_ppf(0.50, alpha, beta) * scale, decimals),
        "p90_pct": round(beta_ppf(0.90, alpha, beta) * scale, decimals),
        "beta_ci95_pct": [
            round(beta_ppf(0.025, alpha, beta) * scale, decimals),
            round(beta_ppf(0.975, alpha, beta) * scale, decimals),
        ],
    }


def _run_bayesian_bootstrap_funnel(*, n_trials: int, seed: int) -> dict[str, Any]:
    """Run 10,000-trial 3-stage Beta(7,193) -> Beta(9,11) -> Beta(10,10) 12-cohort 1,200-account funnel."""
    rng = np.random.default_rng(seed)

    # Exact stage priors
    a1, b1 = 7.0, 193.0
    a2, b2 = 9.0, 11.0
    a3, b3 = 10.0, 10.0

    # 1. Hierarchical Shared-Regime Bayesian Bootstrap (epistemic uncertainty shared across 12 cohorts)
    p1_shared = rng.beta(a1, b1, size=n_trials)
    p2_shared = rng.beta(a2, b2, size=n_trials)
    p3_shared = rng.beta(a3, b3, size=n_trials)

    # Simulate 12 cohorts x 100 accounts = 1,200 accounts per trial
    s1_shared_mat = rng.binomial(ACCOUNTS_PER_COHORT, p1_shared[:, None], size=(n_trials, COHORTS_COUNT))
    s2_shared_mat = rng.binomial(s1_shared_mat, p2_shared[:, None])
    s3_shared_mat = rng.binomial(s2_shared_mat, p3_shared[:, None])

    s1_shared = s1_shared_mat.sum(axis=1).astype(np.float64)
    s2_shared = s2_shared_mat.sum(axis=1).astype(np.float64)
    s3_shared = s3_shared_mat.sum(axis=1).astype(np.float64)
    e2e_shared_pct = 100.0 * s3_shared / TOTAL_ACCOUNTS
    zero_shared = int(np.sum(s3_shared == 0))

    # 2. Independent 12-Cohort Bayesian Portfolio (cohort-specific Beta draws -> diversification effect)
    p1_ind = rng.beta(a1, b1, size=(n_trials, COHORTS_COUNT))
    p2_ind = rng.beta(a2, b2, size=(n_trials, COHORTS_COUNT))
    p3_ind = rng.beta(a3, b3, size=(n_trials, COHORTS_COUNT))

    s1_ind_mat = rng.binomial(ACCOUNTS_PER_COHORT, p1_ind)
    s2_ind_mat = rng.binomial(s1_ind_mat, p2_ind)
    s3_ind_mat = rng.binomial(s2_ind_mat, p3_ind)

    s1_ind = s1_ind_mat.sum(axis=1).astype(np.float64)
    s2_ind = s2_ind_mat.sum(axis=1).astype(np.float64)
    s3_ind = s3_ind_mat.sum(axis=1).astype(np.float64)
    e2e_ind_pct = 100.0 * s3_ind / TOTAL_ACCOUNTS
    zero_ind = int(np.sum(s3_ind == 0))

    # 3. Naive Point-Estimate Binomial Baseline (plugs in fixed means 3.5%, 45%, 50% — ignores epistemic risk)
    m1, m2, m3 = a1 / (a1 + b1), a2 / (a2 + b2), a3 / (a3 + b3)
    s1_naive = rng.binomial(TOTAL_ACCOUNTS, m1, size=n_trials).astype(np.float64)
    s2_naive = rng.binomial(s1_naive.astype(np.int64), m2).astype(np.float64)
    s3_naive = rng.binomial(s2_naive.astype(np.int64), m3).astype(np.float64)
    e2e_naive_pct = 100.0 * s3_naive / TOTAL_ACCOUNTS
    zero_naive = int(np.sum(s3_naive == 0))

    shared_summary = _summarize_distribution(s3_shared, decimals=2)
    ind_summary = _summarize_distribution(s3_ind, decimals=2)
    naive_summary = _summarize_distribution(s3_naive, decimals=2)

    return {
        "n_trials": n_trials,
        "cohorts": COHORTS_COUNT,
        "accounts_per_cohort": ACCOUNTS_PER_COHORT,
        "total_accounts": TOTAL_ACCOUNTS,
        "stage_priors": {
            "stage1_outreach_to_qualified_beta_7_193": _exact_beta_summary(a1, b1),
            "stage2_qualified_to_pilot_beta_9_11": _exact_beta_summary(a2, b2),
            "stage3_pilot_to_retained_beta_10_10": _exact_beta_summary(a3, b3),
            "analytic_expected_e2e_conversion_pct": round(100.0 * m1 * m2 * m3, 4),
            "analytic_expected_retained_accounts": round(TOTAL_ACCOUNTS * m1 * m2 * m3, 2),
        },
        "models": {
            "bayesian_hierarchical_shared_regime": {
                "stage1_qualified_accounts": _summarize_distribution(s1_shared, decimals=2),
                "stage2_paid_pilots": _summarize_distribution(s2_shared, decimals=2),
                "stage3_retained_accounts": shared_summary,
                "e2e_survival_rate_pct": _summarize_distribution(e2e_shared_pct, decimals=3),
                "zero_retention_trials": zero_shared,
                "zero_retention_prob_pct": round(100.0 * zero_shared / n_trials, 2),
                "zero_retention_wilson_ci95": wilson_ci_95(zero_shared, n_trials),
                "zero_retention_beta_binomial_ci95": beta_binomial_ci_95(zero_shared, n_trials),
            },
            "bayesian_independent_12cohort_portfolio": {
                "stage1_qualified_accounts": _summarize_distribution(s1_ind, decimals=2),
                "stage2_paid_pilots": _summarize_distribution(s2_ind, decimals=2),
                "stage3_retained_accounts": ind_summary,
                "e2e_survival_rate_pct": _summarize_distribution(e2e_ind_pct, decimals=3),
                "zero_retention_trials": zero_ind,
                "zero_retention_prob_pct": round(100.0 * zero_ind / n_trials, 2),
                "zero_retention_wilson_ci95": wilson_ci_95(zero_ind, n_trials),
                "zero_retention_beta_binomial_ci95": beta_binomial_ci_95(zero_ind, n_trials),
            },
            "naive_point_estimate_binomial_baseline": {
                "stage1_qualified_accounts": _summarize_distribution(s1_naive, decimals=2),
                "stage2_paid_pilots": _summarize_distribution(s2_naive, decimals=2),
                "stage3_retained_accounts": naive_summary,
                "e2e_survival_rate_pct": _summarize_distribution(e2e_naive_pct, decimals=3),
                "zero_retention_trials": zero_naive,
                "zero_retention_prob_pct": round(100.0 * zero_naive / n_trials, 2),
                "zero_retention_wilson_ci95": wilson_ci_95(zero_naive, n_trials),
                "zero_retention_beta_binomial_ci95": beta_binomial_ci_95(zero_naive, n_trials),
            },
        },
        "epistemic_uncertainty_spread_ratio_x": round(
            shared_summary["p10_to_p90_spread"] / max(naive_summary["p10_to_p90_spread"], 1e-6),
            2,
        ),
        "cohort_diversification_spread_reduction_pct": round(
            100.0
            * (shared_summary["p10_to_p90_spread"] - ind_summary["p10_to_p90_spread"])
            / max(shared_summary["p10_to_p90_spread"], 1e-6),
            2,
        ),
    }


def _simulate_sprt_vs_naive(
    *,
    rng: np.random.Generator,
    n_trials: int,
    max_n: int,
    p_true: np.ndarray | float,
    p0: float,
    p1: float,
    alpha: float,
    beta: float,
    naive_n: int = 15,
    naive_cutoff_rate: float = 0.02,
) -> dict[str, Any]:
    """Vectorized sequential evaluation of Naive (n=15, <2%) vs Wald SPRT (H0=p0 vs H1=p1)."""
    if isinstance(p_true, np.ndarray):
        probs = p_true[:, None]
    else:
        probs = np.full((n_trials, 1), float(p_true), dtype=np.float64)

    # Sample Bernoulli stream (n_trials x max_n)
    draws = rng.random(size=(n_trials, max_n)) < probs
    cum_conv = np.cumsum(draws, axis=1)
    n_grid = np.arange(1, max_n + 1, dtype=np.float64)[None, :]

    # Naive rule: inspect once at n = naive_n; prune if observed conversion rate < naive_cutoff_rate
    naive_conv = cum_conv[:, naive_n - 1]
    naive_pruned_mask = (naive_conv / float(naive_n)) < naive_cutoff_rate
    naive_pruned = int(np.sum(naive_pruned_mask))

    # Wald SPRT exact log-likelihood ratio at each sample n = 1..max_n
    log_a = math.log((1.0 - beta) / alpha)
    log_b = math.log(beta / (1.0 - alpha))
    llr_1 = math.log(p1 / p0)
    llr_0 = math.log((1.0 - p1) / (1.0 - p0))
    llr = cum_conv * llr_1 + (n_grid - cum_conv) * llr_0

    hit_lower = llr <= log_b
    hit_upper = llr >= log_a
    hit_any = hit_lower | hit_upper

    # Find first stopping index per trial (or max_n if truncated)
    any_stopped = np.any(hit_any, axis=1)
    first_idx = np.argmax(hit_any, axis=1)
    stop_n = np.where(any_stopped, first_idx + 1, max_n)
    row_idx = np.arange(n_trials)
    sprt_pruned_mask = any_stopped & hit_lower[row_idx, first_idx]
    sprt_accepted_mask = any_stopped & hit_upper[row_idx, first_idx]
    sprt_premature_before_77_mask = sprt_pruned_mask & (stop_n < 77)

    sprt_pruned = int(np.sum(sprt_pruned_mask))
    sprt_accepted = int(np.sum(sprt_accepted_mask))
    sprt_premature_lt77 = int(np.sum(sprt_premature_before_77_mask))
    sprt_truncated = n_trials - sprt_pruned - sprt_accepted

    return {
        "n_trials": n_trials,
        "max_horizon_n": max_n,
        "naive_n15_lt2pct": {
            "pruned_count": naive_pruned,
            "prune_rate_pct": round(100.0 * naive_pruned / n_trials, 2),
            "prune_rate_wilson_ci95": wilson_ci_95(naive_pruned, n_trials),
            "prune_rate_beta_binomial_ci95": beta_binomial_ci_95(naive_pruned, n_trials),
        },
        "wald_sprt_n77_floor": {
            "premature_pruned_before_n77_count": sprt_premature_lt77,
            "premature_pruned_before_n77_pct": round(100.0 * sprt_premature_lt77 / n_trials, 2),
            "premature_lt77_wilson_ci95": wilson_ci_95(sprt_premature_lt77, n_trials),
            "premature_lt77_beta_binomial_ci95": beta_binomial_ci_95(sprt_premature_lt77, n_trials),
            "full_horizon_pruned_count": sprt_pruned,
            "full_horizon_prune_rate_pct": round(100.0 * sprt_pruned / n_trials, 2),
            "full_horizon_prune_wilson_ci95": wilson_ci_95(sprt_pruned, n_trials),
            "full_horizon_prune_beta_binomial_ci95": beta_binomial_ci_95(sprt_pruned, n_trials),
            "accepted_viable_count": sprt_accepted,
            "truncated_inconclusive_count": sprt_truncated,
            "mean_stopping_sample_n": round(float(np.mean(stop_n)), 2),
            "median_stopping_sample_n": round(float(np.median(stop_n)), 2),
        },
    }


def _run_wald_sprt_vertical_pruning(*, n_trials: int, seed: int) -> dict[str, Any]:
    """Prove Wald SPRT n >= 77 zero-conversion floor eliminates premature Type-I pruning errors."""
    rng = np.random.default_rng(seed)
    p0 = 0.01  # Unviable / dead vertical floor (1.0%)
    p1 = 0.03  # Viable vertical minimum target (3.0%, conservative under Beta(7,193) mean 3.5%)
    alpha = 0.05  # False-keep bound on dead vertical
    beta = 0.20  # False-prune bound on viable vertical (80% power)

    log_a = math.log((1.0 - beta) / alpha)
    log_b = math.log(beta / (1.0 - alpha))
    llr_0 = math.log((1.0 - p1) / (1.0 - p0))
    exact_n_zero_raw = log_b / llr_0
    zero_conversion_floor_n = math.ceil(exact_n_zero_raw)

    # Analytic premature error of naive n=15 <2% cutoff on viable 3.5% vertical (0/15 conversions)
    analytic_naive_false_prune_p35_pct = round(100.0 * ((1.0 - 0.035) ** 15), 2)
    analytic_naive_false_prune_p30_pct = round(100.0 * ((1.0 - 0.030) ** 15), 2)

    viable_mean_3_5 = _simulate_sprt_vs_naive(
        rng=rng, n_trials=n_trials, max_n=300, p_true=0.035, p0=p0, p1=p1, alpha=alpha, beta=beta
    )
    viable_h1_3_0 = _simulate_sprt_vs_naive(
        rng=rng, n_trials=n_trials, max_n=300, p_true=0.030, p0=p0, p1=p1, alpha=alpha, beta=beta
    )
    viable_beta_prior = _simulate_sprt_vs_naive(
        rng=rng,
        n_trials=n_trials,
        max_n=300,
        p_true=rng.beta(7.0, 193.0, size=n_trials),
        p0=p0,
        p1=p1,
        alpha=alpha,
        beta=beta,
    )
    dead_vertical_0_5 = _simulate_sprt_vs_naive(
        rng=rng, n_trials=n_trials, max_n=300, p_true=0.005, p0=p0, p1=p1, alpha=alpha, beta=beta
    )

    naive_err_35 = viable_mean_3_5["naive_n15_lt2pct"]["prune_rate_pct"]
    sprt_err_35 = viable_mean_3_5["wald_sprt_n77_floor"]["full_horizon_prune_rate_pct"]

    return {
        "sprt_design": {
            "h0_dead_vertical_p0": p0,
            "h1_viable_vertical_p1": p1,
            "alpha_false_keep": alpha,
            "beta_false_prune": beta,
            "upper_threshold_log_A": round(log_a, 4),
            "lower_threshold_log_B": round(log_b, 4),
            "per_zero_llr": round(llr_0, 6),
            "exact_zero_conversion_n": round(exact_n_zero_raw, 3),
            "zero_conversion_floor_n": zero_conversion_floor_n,
            "analytic_naive_n15_false_prune_at_p3_5_pct": analytic_naive_false_prune_p35_pct,
            "analytic_naive_n15_false_prune_at_p3_0_pct": analytic_naive_false_prune_p30_pct,
        },
        "scenarios": {
            "viable_vertical_p3_5_beta_mean": viable_mean_3_5,
            "viable_vertical_p3_0_h1_boundary": viable_h1_3_0,
            "viable_vertical_beta_7_193_prior": viable_beta_prior,
            "dead_vertical_p0_5_true_prune": dead_vertical_0_5,
        },
        "summary_comparison_p3_5": {
            "naive_n15_false_prune_pct": naive_err_35,
            "wald_sprt_premature_lt77_prune_pct": viable_mean_3_5["wald_sprt_n77_floor"][
                "premature_pruned_before_n77_pct"
            ],
            "wald_sprt_full_horizon_false_prune_pct": sprt_err_35,
            "false_prune_reduction_pp": round(naive_err_35 - sprt_err_35, 2),
            "false_prune_reduction_factor_x": round(naive_err_35 / max(sprt_err_35, 0.01), 2),
            "dead_vertical_true_prune_power_pct": dead_vertical_0_5["wald_sprt_n77_floor"][
                "full_horizon_prune_rate_pct"
            ],
        },
    }


def _run_bounded_repair_gross_margin(*, n_trials: int, seed: int) -> dict[str, Any]:
    """Quantify <=3-round bounded causal repair + ACH $5-cap vs 20x retry storms + 4.1% CC fee."""
    rng = np.random.default_rng(seed)

    monthly_mrr_usd = 2500.0
    workflows_per_month = 120
    base_workflow_cost_usd = 1.50
    base_compute_usd = workflows_per_month * base_workflow_cost_usd  # $180.00/mo
    fixed_infra_usd = 150.00  # Hosting, WAL storage, observability
    cost_per_repair_round_usd = 3.50  # Frontier LLM + sandbox verification cost per round

    # Payment rail fees
    cc_fee_rate = 0.041  # 4.1% blended credit-card + dispute/retry fee
    ach_rate = 0.008  # 0.8% ACH capped at $5.00
    ach_cap_usd = 5.00
    cc_fee_usd = round(monthly_mrr_usd * cc_fee_rate, 2)  # $102.50
    ach_fee_usd = round(min(monthly_mrr_usd * ach_rate, ach_cap_usd), 2)  # $5.00

    # Monthly exception/defect incident counts drawn from Beta(12, 88) (mean 12% of 120 workflows)
    p_exception = rng.beta(12.0, 88.0, size=n_trials)
    incidents = rng.binomial(workflows_per_month, p_exception)

    # Candidate: <=3-round bounded causal repair (55% R1, 32% R2, 13% R3/escalate -> mean 1.58, hard max=3)
    # Vectorized draw of total bounded repair rounds across each trial's incidents
    bounded_rounds = np.zeros(n_trials, dtype=np.int64)
    unbounded_rounds = np.zeros(n_trials, dtype=np.int64)
    max_bounded_rounds_per_incident = 0
    max_unbounded_rounds_per_incident = 0

    for t in range(n_trials):
        k = int(incidents[t])
        if k == 0:
            continue
        r_b = rng.choice([1, 2, 3], size=k, p=[0.55, 0.32, 0.13])
        # Unbounded 20x retry storms: Poisson(20) clipped to [5, 40] (mean ~20x retries per storm)
        r_u = np.clip(rng.poisson(20.0, size=k), 5, 40)
        bounded_rounds[t] = int(r_b.sum())
        unbounded_rounds[t] = int(r_u.sum())
        mb = int(r_b.max())
        mu = int(r_u.max())
        if mb > max_bounded_rounds_per_incident:
            max_bounded_rounds_per_incident = mb
        if mu > max_unbounded_rounds_per_incident:
            max_unbounded_rounds_per_incident = mu

    bounded_repair_cost = bounded_rounds.astype(np.float64) * cost_per_repair_round_usd
    unbounded_repair_cost = unbounded_rounds.astype(np.float64) * cost_per_repair_round_usd

    # Total monthly COGS & Gross Margin (%)
    unbounded_total_cogs = base_compute_usd + fixed_infra_usd + unbounded_repair_cost + cc_fee_usd
    bounded_total_cogs = base_compute_usd + fixed_infra_usd + bounded_repair_cost + ach_fee_usd

    unbounded_gm_pct = 100.0 * (monthly_mrr_usd - unbounded_total_cogs) / monthly_mrr_usd
    bounded_gm_pct = 100.0 * (monthly_mrr_usd - bounded_total_cogs) / monthly_mrr_usd
    gm_delta_pp = bounded_gm_pct - unbounded_gm_pct

    # Attribution decomposition
    repair_savings_usd = unbounded_repair_cost - bounded_repair_cost
    repair_margin_gain_pp = 100.0 * repair_savings_usd / monthly_mrr_usd
    payment_fee_savings_usd = cc_fee_usd - ach_fee_usd
    payment_margin_gain_pp = round(100.0 * payment_fee_savings_usd / monthly_mrr_usd, 2)

    # SLA/Healthy Gross Margin >= 75% attainment rate
    healthy_unbounded = int(np.sum(unbounded_gm_pct >= 75.0))
    healthy_bounded = int(np.sum(bounded_gm_pct >= 75.0))

    # Multi-tier invoice payment rail sensitivity
    invoice_tiers = []
    for inv in [1000.0, 2500.0, 5000.0, 10000.0]:
        cc_f = round(inv * cc_fee_rate, 2)
        ach_f = round(min(inv * ach_rate, ach_cap_usd), 2)
        saved = round(cc_f - ach_f, 2)
        invoice_tiers.append(
            {
                "invoice_usd": inv,
                "credit_card_4_1pct_fee_usd": cc_f,
                "ach_5cap_fee_usd": ach_f,
                "ach_effective_rate_pct": round(100.0 * ach_f / inv, 3),
                "monthly_savings_usd": saved,
                "margin_preserved_pp": round(100.0 * saved / inv, 2),
                "fee_reduction_pct": round(100.0 * saved / cc_f, 2),
            }
        )

    return {
        "n_trials": n_trials,
        "unit_economics_assumptions": {
            "monthly_mrr_usd": monthly_mrr_usd,
            "workflows_per_month": workflows_per_month,
            "base_compute_usd": base_compute_usd,
            "fixed_infra_usd": fixed_infra_usd,
            "cost_per_repair_round_usd": cost_per_repair_round_usd,
            "exception_rate_prior": "Beta(12, 88)",
            "credit_card_fee_rate_pct": round(cc_fee_rate * 100.0, 2),
            "ach_fee_rate_pct": round(ach_rate * 100.0, 2),
            "ach_fee_cap_usd": ach_cap_usd,
        },
        "baseline_unbounded_20x_plus_cc_4_1pct": {
            "max_rounds_observed_per_incident": max_unbounded_rounds_per_incident,
            "mean_repair_rounds_per_incident": round(float(unbounded_rounds.sum() / max(incidents.sum(), 1)), 2),
            "monthly_repair_cost_usd": _summarize_distribution(unbounded_repair_cost, decimals=2),
            "monthly_payment_fee_usd": cc_fee_usd,
            "monthly_total_cogs_usd": _summarize_distribution(unbounded_total_cogs, decimals=2),
            "gross_margin_pct": _summarize_distribution(unbounded_gm_pct, decimals=2),
            "healthy_margin_ge_75pct_trials": healthy_unbounded,
            "healthy_margin_ge_75pct_rate_pct": round(100.0 * healthy_unbounded / n_trials, 2),
            "healthy_margin_wilson_ci95": wilson_ci_95(healthy_unbounded, n_trials),
            "healthy_margin_beta_binomial_ci95": beta_binomial_ci_95(healthy_unbounded, n_trials),
        },
        "candidate_bounded_3round_plus_ach_5cap": {
            "hard_round_cap": 3,
            "max_rounds_observed_per_incident": max_bounded_rounds_per_incident,
            "mean_repair_rounds_per_incident": round(float(bounded_rounds.sum() / max(incidents.sum(), 1)), 2),
            "monthly_repair_cost_usd": _summarize_distribution(bounded_repair_cost, decimals=2),
            "monthly_payment_fee_usd": ach_fee_usd,
            "monthly_total_cogs_usd": _summarize_distribution(bounded_total_cogs, decimals=2),
            "gross_margin_pct": _summarize_distribution(bounded_gm_pct, decimals=2),
            "healthy_margin_ge_75pct_trials": healthy_bounded,
            "healthy_margin_ge_75pct_rate_pct": round(100.0 * healthy_bounded / n_trials, 2),
            "healthy_margin_wilson_ci95": wilson_ci_95(healthy_bounded, n_trials),
            "healthy_margin_beta_binomial_ci95": beta_binomial_ci_95(healthy_bounded, n_trials),
        },
        "margin_preservation_attribution": {
            "total_gross_margin_delta_pp": _summarize_distribution(gm_delta_pp, decimals=2),
            "bounded_repair_margin_gain_pp": _summarize_distribution(repair_margin_gain_pp, decimals=2),
            "repair_compute_burn_reduction_pct": round(
                100.0 * float(np.sum(repair_savings_usd)) / max(float(np.sum(unbounded_repair_cost)), 1e-6),
                2,
            ),
            "ach_5cap_vs_cc_4_1pct_savings_usd": round(payment_fee_savings_usd, 2),
            "ach_5cap_margin_gain_pp": payment_margin_gain_pp,
            "payment_fee_reduction_pct": round(100.0 * payment_fee_savings_usd / cc_fee_usd, 2),
        },
        "invoice_tier_payment_sensitivity": invoice_tiers,
    }


def run_experiment_6(
    *,
    seed: int = DEFAULT_BOOTSTRAP_SEED,
    n_trials: int = DEFAULT_N_TRIALS,
) -> dict[str, Any]:
    """Execute Experiment E6-10K: Bayesian Bootstrap Funnel, Wald SPRT Pruning & Gross-Margin Control."""
    funnel = _run_bayesian_bootstrap_funnel(n_trials=n_trials, seed=seed)
    sprt = _run_wald_sprt_vertical_pruning(n_trials=n_trials, seed=seed + 100)
    margin = _run_bounded_repair_gross_margin(n_trials=n_trials, seed=seed + 200)

    return {
        "experiment": "E6-10K_Bayesian_Funnel_Wald_SPRT_and_Bounded_Margin",
        "workload_class": WORKLOAD_CLASS,
        "bootstrap_seed": seed,
        "n_trials": n_trials,
        "bayesian_bootstrap_funnel": funnel,
        "wald_sprt_vertical_pruning": sprt,
        "bounded_repair_gross_margin": margin,
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment_6(), indent=2))
