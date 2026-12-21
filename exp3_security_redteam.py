"""Backwards-compatible re-export shim for Experiment E3-100."""

from benchmarks.exp3_security_redteam import *  # noqa: F401,F403

if __name__ == "__main__":
    import json

    print(json.dumps(run_experiment_3(), indent=2))
