"""Backwards-compatible re-export shim for Experiment E4-12."""

from benchmarks.exp4_noncoder_idea_to_prod import *  # noqa: F401,F403

if __name__ == "__main__":
    import json

    print(json.dumps(run_experiment_4(), indent=2))
