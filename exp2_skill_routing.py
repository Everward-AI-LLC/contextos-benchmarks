"""Backwards-compatible re-export shim for Experiment E2-250."""

from benchmarks.exp2_skill_routing import *  # noqa: F401,F403

if __name__ == "__main__":
    import json

    print(json.dumps(run_experiment_2(), indent=2))
