"""Backwards-compatible re-export shim for Experiment E1-500."""

from benchmarks.exp1_vault_topology import *  # noqa: F401,F403

if __name__ == "__main__":
    import json

    print(json.dumps(run_experiment_1(), indent=2))
