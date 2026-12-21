"""Backwards-compatible re-export shim for Experiment E6-10K."""

from benchmarks.exp6_bayesian_funnel_sprt_margin import *  # noqa: F401,F403

if __name__ == "__main__":
    import json

    print(json.dumps(run_experiment_6(), indent=2))
