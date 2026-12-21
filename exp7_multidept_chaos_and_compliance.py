"""Backwards-compatible re-export shim for Experiment E7-650."""

from benchmarks.exp7_multidept_chaos_and_compliance import *  # noqa: F401,F403

if __name__ == "__main__":
    import json

    print(json.dumps(run_experiment_7(), indent=2))
